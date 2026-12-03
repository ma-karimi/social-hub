from functools import lru_cache
from uuid import UUID

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


from social_hub.infrastructure.platforms.zernio import ZernioTenantBinding


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,

    )

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://socialhub:secret@localhost:5432/socialhub"
    redis_url: str = "redis://localhost:6379/0"
    encryption_key: str = ""
    webhook_base_url: str = ""

    instagram_public_base_url: str = ""
    zernio_tenant_bindings: dict[UUID, ZernioTenantBinding] = Field(default_factory=dict)

    @field_validator("zernio_tenant_bindings")
    @classmethod
    def require_separate_profiles(cls, bindings):
        if len({binding.profile_id for binding in bindings.values()}) != len(bindings):
            raise ValueError("Each tenant needs a separate Zernio profile")
        return bindings

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
