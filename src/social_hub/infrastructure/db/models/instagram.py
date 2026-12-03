from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from social_hub.infrastructure.db.models.base import Base


class InstagramAccount(Base):
    __tablename__ = "instagram_accounts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    profile_id: Mapped[str] = mapped_column(String(255))
    upstream_id: Mapped[str] = mapped_column(String(255), unique=True)
    username: Mapped[str] = mapped_column(String(255))


class InstagramConnectSession(Base):
    __tablename__ = "instagram_connect_sessions"
    __table_args__ = (
        UniqueConstraint("launch_hash"),
        UniqueConstraint("callback_hash"),
    )

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    profile_id: Mapped[str] = mapped_column(String(255))
    launch_hash: Mapped[str] = mapped_column(String(64))
    callback_hash: Mapped[str] = mapped_column(String(64))
    return_url: Mapped[str]
    authorization: Mapped[bytes | None]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(20))
    error_code: Mapped[str | None] = mapped_column(String(64))
    account_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("instagram_accounts.id", ondelete="SET NULL")
    )
