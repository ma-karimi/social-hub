import os
from contextlib import asynccontextmanager
from types import SimpleNamespace
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from social_hub.api.v2 import instagram
from social_hub.config import Settings
from social_hub.infrastructure.db.models import InstagramAccount, TenantModel
from social_hub.infrastructure.db.session import create_session_factory
from social_hub.infrastructure.encryption.credential_encryptor import FernetEncryptor
from social_hub.infrastructure.platforms.zernio import ZernioClient, ZernioError
from social_hub.main import create_app
from social_hub.shared.utils import hash_api_key

pytestmark = pytest.mark.skipif(
    not os.getenv("IG_TEST_DATABASE_URL"), reason="requires a migrated PostgreSQL test database"
)

BASE = "https://social.example"
RETURN = "https://customer.example/instagram/return?reference=abc"
API = "/api/v2/social"


@pytest.fixture
async def flow(monkeypatch, fernet_key):
    tenant_id, other_id = uuid4(), uuid4()
    key, other_key = uuid4().hex, uuid4().hex
    accounts = []
    calls = []
    settings = Settings(
        instagram_public_base_url=BASE,
        encryption_key=fernet_key,
        zernio_tenant_bindings={
            tenant_id: {"profile_id": "p1", "api_key": "scoped-1", "return_origins": ["https://customer.example"]},
            other_id: {"profile_id": "p2", "api_key": "scoped-2"},
        },
    )
    monkeypatch.setattr(instagram, "get_settings", lambda: settings)
    factory = create_session_factory(os.environ["IG_TEST_DATABASE_URL"])

    async def zernio(self, path, params):
        calls.append((self.binding.profile_id, path, params))
        if path == "connect/instagram":
            return {"authUrl": "https://instagram.com/oauth/authorize"}
        if accounts == ["error"]:
            raise ZernioError
        return {"accounts": accounts}

    monkeypatch.setattr(ZernioClient, "_get", zernio)
    async with factory.begin() as db:
        db.add_all([
            TenantModel(id=tenant_id, name="Tenant", api_key_hash=hash_api_key(key)),
            TenantModel(id=other_id, name="Other", api_key_hash=hash_api_key(other_key)),
        ])

    @asynccontextmanager
    async def lifespan(app):
        yield

    app = create_app(lifespan)
    app.state.container = SimpleNamespace(session_factory=factory, encryptor=FernetEncryptor(fernet_key))
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        yield SimpleNamespace(
            client=client, accounts=accounts, calls=calls, factory=factory,
            tenant_id=tenant_id, key=key, headers={"X-API-Key": key}, other_headers={"X-API-Key": other_key},
        )
    async with factory.begin() as db:
        for id_ in (tenant_id, other_id):
            await db.delete(await db.get(TenantModel, id_))
    await factory.kw["bind"].dispose()


async def begin(flow, return_url=RETURN):
    return await flow.client.post(
        API + "/connect-sessions", headers=flow.headers,
        json={"platform": "instagram", "return_url": return_url},
    )


def callback_url(flow):
    profile, path, params = flow.calls[-1]
    assert (profile, path, params["loginMethod"]) == ("p1", "connect/instagram", "instagram_login")
    return params["redirect_url"]


async def complete(flow, callback, profile="p1"):
    return await flow.client.get(
        callback, params={"connected": "instagram", "profileId": profile, "accountId": "ig-1"},
    )


def add_account(flow, profile="p1"):
    flow.accounts.append({
        "_id": "ig-1", "platform": "instagram", "profileId": {"_id": profile},
        "username": "creator", "isActive": True,
    })


async def test_api_connect_checks_tenant_and_reuses_account(flow):
    add_account(flow)
    started = await begin(flow)
    assert started.status_code == 201
    callback = callback_url(flow)
    info = started.json()
    status_url = API + "/connect-sessions/" + info["connect_token"]
    assert (await flow.client.get(status_url, headers=flow.other_headers)).status_code == 404
    assert (await flow.client.get(status_url, headers=flow.headers)).json()["status"] == "authorizing"
    launch = await flow.client.get(info["authorize_url"])
    assert launch.headers["location"] == "https://instagram.com/oauth/authorize"
    finished = await complete(flow, callback)
    assert finished.status_code == 303
    assert finished.headers["location"] == RETURN
    status = (await flow.client.get(status_url, headers=flow.headers)).json()
    assert status["status"] == "completed" and status["username"] == "creator"
    assert (await complete(flow, callback)).status_code == 303
    second = (await begin(flow)).json()
    await complete(flow, callback_url(flow))
    another = await flow.client.get(API + "/connect-sessions/" + second["connect_token"], headers=flow.headers)
    assert status["account_id"] == another.json()["account_id"]
    async with flow.factory() as db:
        assert await db.scalar(select(func.count()).select_from(InstagramAccount).where(
            InstagramAccount.tenant_id == flow.tenant_id
        )) == 1


@pytest.mark.parametrize(
    ("case", "error"),
    [
        ("other-profile", "INSTAGRAM_ACCOUNT_UNVERIFIED"),
        ("denied", "INSTAGRAM_AUTHORIZATION_DENIED"),
        ("upstream", "INSTAGRAM_UPSTREAM_UNAVAILABLE"),
        ("expired", None),
    ],
)
async def test_connect_failed_or_expired(flow, case, error):
    from datetime import UTC, datetime, timedelta

    from social_hub.infrastructure.db.models import InstagramConnectSession

    bad_url = await begin(flow, "https://customer.example.evil.test/return")
    assert bad_url.status_code == 400
    info = (await begin(flow)).json()
    callback = callback_url(flow)
    if case == "denied":
        await flow.client.get(callback, params={"error": "access_denied"})
    else:
        if case == "expired":
            async with flow.factory.begin() as db:
                row = await db.get(InstagramConnectSession, hash_api_key(info["connect_token"]))
                row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        if case == "upstream":
            flow.accounts.append("error")
        else:
            add_account(flow, profile="p2")
        await complete(flow, callback)
    status = (await flow.client.get(
        API + "/connect-sessions/" + info["connect_token"], headers=flow.headers
    )).json()
    assert status["status"] == ("failed" if error else "expired")
    assert status.get("error_code") == error
    assert "account_id" not in status


async def test_panel_connect_uses_same_backend(flow):
    add_account(flow)
    panel = await flow.client.get("/app/connections")
    assert panel.status_code == 200
    started = await flow.client.post(
        "/app/connections", data={"api_key": flow.key}, headers={"Origin": BASE}
    )
    assert started.status_code == 303
    assert "HttpOnly" in started.headers["set-cookie"]
    assert flow.key not in started.headers["set-cookie"]
    launch = await flow.client.get(started.headers["location"])
    assert launch.status_code == 302
    finished = await complete(flow, callback_url(flow))
    assert urlsplit(finished.headers["location"]).path == "/app/connections/return"
    result = await flow.client.get(finished.headers["location"])
    assert result.status_code == 200 and "@creator" in result.text
