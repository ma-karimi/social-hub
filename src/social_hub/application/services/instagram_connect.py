from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from social_hub.config import Settings
from social_hub.infrastructure.db.models.instagram import InstagramAccount, InstagramConnectSession
from social_hub.infrastructure.db.models.tenant import TenantModel
from social_hub.infrastructure.encryption.credential_encryptor import FernetEncryptor
from social_hub.infrastructure.platforms.zernio import ZernioClient, ZernioError
from social_hub.shared.utils import hash_api_key

SOCIAL_PATH = "/api/v2/social"
PANEL_RETURN_PATH = "/app/connections/return"
SESSION_TTL = timedelta(minutes=15)


class ConnectError(Exception):
    def __init__(self, status_code: int, code: str):
        self.status_code = status_code
        self.code = code


def https_origin(url: str) -> str | None:
    if any(ord(char) <= 32 or ord(char) >= 127 or char == "\\" for char in url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname or parts.username is not None:
            return None
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    return f"https://{host}" + (f":{port}" if port not in (None, 443) else "")


class InstagramConnectService:
    def __init__(self, db: AsyncSession, settings: Settings, encryptor: FernetEncryptor):
        self.db = db
        self.settings = settings
        self.encryptor = encryptor

    @property
    def base_url(self) -> str:
        value = self.settings.instagram_public_base_url.rstrip("/")
        if https_origin(value) != value or not self.settings.encryption_key:
            raise ConnectError(503, "INSTAGRAM_CONNECT_UNAVAILABLE")
        return value

    async def start(self, tenant_id: UUID, return_url: str, *, panel: bool = False) -> dict:
        base_url = self.base_url
        binding = self.settings.zernio_tenant_bindings.get(tenant_id)
        if binding is None:
            raise ConnectError(503, "INSTAGRAM_CONNECT_UNAVAILABLE")
        allowed_origins = [base_url] if panel else binding.return_origins
        origin = https_origin(return_url)
        if origin is None or origin not in allowed_origins:
            raise ConnectError(400, "RETURN_URL_NOT_ALLOWED")

        token = f"ctk_{token_urlsafe(32)}"
        launch_token = token_urlsafe(32)
        callback_token = token_urlsafe(32)
        callback = f"{base_url}{SOCIAL_PATH}/connect/callback/{callback_token}"
        try:
            auth_url = await ZernioClient(binding).authorize(callback)
        except ZernioError:
            raise ConnectError(502, "INSTAGRAM_UPSTREAM_UNAVAILABLE") from None

        expires_at = datetime.now(UTC) + SESSION_TTL
        self.db.add(InstagramConnectSession(
            token_hash=hash_api_key(token),
            launch_hash=hash_api_key(launch_token),
            callback_hash=hash_api_key(callback_token),
            tenant_id=tenant_id,
            profile_id=binding.profile_id,
            return_url=return_url,
            authorization=self.encryptor.encrypt({"url": auth_url}),
            expires_at=expires_at,
            status="authorizing",
        ))
        return {
            "connect_token": token,
            "authorize_url": f"{base_url}{SOCIAL_PATH}/connect/go/{launch_token}",
            "status": "authorizing",
            "expires_at": expires_at,
        }

    async def status(self, tenant_id: UUID, token: str) -> dict:
        session = await self.db.get(InstagramConnectSession, hash_api_key(token))
        if session is None or session.tenant_id != tenant_id:
            raise ConnectError(404, "CONNECT_SESSION_NOT_FOUND")
        status = session.status
        if status == "authorizing" and session.expires_at <= datetime.now(UTC):
            status = "expired"
        result = {"status": status, "expires_at": session.expires_at}
        if status == "completed":
            account = await self.db.get(InstagramAccount, session.account_id)
            if account is not None:
                result.update(account_id=account.id, username=account.username)
        elif status == "failed":
            result["error_code"] = session.error_code
        return result

    async def launch(self, token: str) -> str:
        session = await self.db.scalar(select(InstagramConnectSession).where(
            InstagramConnectSession.launch_hash == hash_api_key(token)
        ))
        if session is None:
            raise ConnectError(404, "CONNECT_SESSION_NOT_FOUND")
        if session.expires_at <= datetime.now(UTC) or session.status != "authorizing":
            raise ConnectError(410, "CONNECT_SESSION_UNAVAILABLE")
        return self.encryptor.decrypt(session.authorization)["url"]

    async def callback(
        self, token: str, connected: str | None, profile_id: str | None,
        upstream_id: str | None, error: str | None,
    ) -> str:
        session = await self.db.scalar(select(InstagramConnectSession).where(
            InstagramConnectSession.callback_hash == hash_api_key(token)
        ).with_for_update())
        if session is None:
            raise ConnectError(404, "CONNECT_SESSION_NOT_FOUND")
        if session.status != "authorizing" or session.expires_at <= datetime.now(UTC):
            return session.return_url

        session.authorization = None
        binding = self.settings.zernio_tenant_bindings.get(session.tenant_id)
        tenant = await self.db.get(TenantModel, session.tenant_id)
        session.status = "failed"
        if binding is None or binding.profile_id != session.profile_id or not tenant or not tenant.is_active:
            session.error_code = "INSTAGRAM_CONNECT_UNAVAILABLE"
        elif error == "access_denied":
            session.error_code = "INSTAGRAM_AUTHORIZATION_DENIED"
        elif error:
            session.error_code = "INSTAGRAM_AUTHORIZATION_FAILED"
        elif connected != "instagram" or profile_id != session.profile_id or not upstream_id:
            session.error_code = "INSTAGRAM_ACCOUNT_UNVERIFIED"
        else:
            await self._register(session, ZernioClient(binding), upstream_id)
        return session.return_url

    async def _register(
        self, session: InstagramConnectSession, client: ZernioClient, upstream_id: str,
    ) -> None:
        try:
            username = await client.account_username(upstream_id)
        except ZernioError:
            session.error_code = "INSTAGRAM_UPSTREAM_UNAVAILABLE"
            return
        if username is None or len(upstream_id) > 255:
            session.error_code = "INSTAGRAM_ACCOUNT_UNVERIFIED"
            return
        statement = insert(InstagramAccount).values(
            id=uuid4(), tenant_id=session.tenant_id, profile_id=session.profile_id,
            upstream_id=upstream_id, username=username,
        ).on_conflict_do_update(
            index_elements=[InstagramAccount.upstream_id],
            set_={"username": username},
            where=(
                (InstagramAccount.tenant_id == session.tenant_id)
                & (InstagramAccount.profile_id == session.profile_id)
            ),
        ).returning(InstagramAccount.id)
        account_id = await self.db.scalar(statement)
        if account_id is None:
            session.error_code = "INSTAGRAM_ACCOUNT_UNVERIFIED"
            return
        session.account_id = account_id
        session.status = "completed"
