"""Add user_youtube_credentials table.

Revision ID: b4d9a8f1c2e3
Revises: a3b4c5d6e7f8
Create Date: 2026-04-27
"""
from alembic import op
import sqlalchemy as sa

revision = "b4d9a8f1c2e3"
down_revision = "a3b4c5d6e7f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_youtube_credentials",
        sa.Column("id", sa.String(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("provider", sa.String(), nullable=False, server_default="youtube"),
        sa.Column("channel_id", sa.String(), nullable=True),
        sa.Column("channel_title", sa.String(), nullable=True),
        sa.Column("access_token", sa.String(), nullable=False),
        sa.Column("refresh_token", sa.String(), nullable=True),
        sa.Column("token_type", sa.String(), nullable=True),
        sa.Column("scope", sa.String(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_user_youtube_credentials_user_id", "user_youtube_credentials", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_user_youtube_credentials_user_id", table_name="user_youtube_credentials")
    op.drop_table("user_youtube_credentials")
