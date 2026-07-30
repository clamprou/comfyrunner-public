"""add_deleted_account_cooldown_table

Revision ID: a1b2c3d4e5f6
Revises: beb77c5c9b2b
Create Date: 2026-02-02

"""
from alembic import op
import sqlalchemy as sa


revision = "a1b2c3d4e5f6"
down_revision = "beb77c5c9b2b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "deleted_account_cooldown",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("identity_hash", sa.String(), nullable=False),
        sa.Column("cooldown_ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_deleted_account_cooldown_identity_hash",
        "deleted_account_cooldown",
        ["identity_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_deleted_account_cooldown_identity_hash", table_name="deleted_account_cooldown")
    op.drop_table("deleted_account_cooldown")
