"""Add Instagram accounts and OAuth connect sessions."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "instagram_accounts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("profile_id", sa.String(255), nullable=False),
        sa.Column("upstream_id", sa.String(255), nullable=False, unique=True),
        sa.Column("username", sa.String(255), nullable=False),
    )
    op.create_index("ix_instagram_accounts_tenant_id", "instagram_accounts", ["tenant_id"])
    op.create_table(
        "instagram_connect_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("profile_id", sa.String(255), nullable=False),
        sa.Column("launch_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("callback_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("return_url", sa.String(), nullable=False),
        sa.Column("authorization", sa.LargeBinary()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error_code", sa.String(64)),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("instagram_accounts.id", ondelete="SET NULL")),
    )
    op.create_index(
        "ix_instagram_connect_sessions_tenant_id", "instagram_connect_sessions", ["tenant_id"]
    )
    op.create_index(
        "ix_instagram_connect_sessions_expires_at", "instagram_connect_sessions", ["expires_at"]
    )


def downgrade() -> None:
    op.drop_table("instagram_connect_sessions")
    op.drop_table("instagram_accounts")
