from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, Field, SecretStr


class ZernioTenantBinding(BaseModel):
    profile_id: str = Field(min_length=1, max_length=255)
    api_key: SecretStr
    return_origins: list[str] = Field(default_factory=list)


class ZernioError(Exception):
    pass


class ZernioClient:
    def __init__(self, binding: ZernioTenantBinding):
        self.binding = binding

    async def _get(self, path: str, params: dict[str, str]) -> dict:
        try:
            async with httpx.AsyncClient(base_url="https://zernio.com/api/v1/", timeout=8) as client:
                response = await client.get(
                    path, params={**params, "profileId": self.binding.profile_id},
                    headers={"Authorization": f"Bearer {self.binding.api_key.get_secret_value()}"},
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError):
            raise ZernioError from None
        if not isinstance(data, dict):
            raise ZernioError
        return data

    async def authorize(self, callback: str) -> str:
        data = await self._get(
            "connect/instagram", {"loginMethod": "instagram_login", "redirect_url": callback}
        )
        url = data.get("authUrl")
        if not isinstance(url, str):
            raise ZernioError
        try:
            parsed = urlsplit(url)
        except ValueError:
            raise ZernioError from None
        if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
            raise ZernioError
        return url

    async def account_username(self, account_id: str) -> str | None:
        data = await self._get("accounts", {"platform": "instagram"})
        accounts = data.get("accounts")
        if not isinstance(accounts, list):
            raise ZernioError
        for account in accounts:
            if not isinstance(account, dict):
                continue
            profile = account.get("profileId")
            if isinstance(profile, dict):
                profile = profile.get("_id")
            username = account.get("username")
            if (
                account.get("_id") == account_id and account.get("platform") == "instagram"
                and profile == self.binding.profile_id and account.get("isActive") is True
                and isinstance(username, str) and 0 < len(username) <= 255
            ):
                return username
        return None
