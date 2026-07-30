"""add_reauthenticated_at_to_users

Revision ID: 0d0752d17c01
Revises: ed370f488e75
Create Date: 2026-01-20 17:28:08.544547

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0d0752d17c01'
down_revision = 'ed370f488e75'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add reauthenticated_at column to users table for OAuth re-authentication
    op.add_column('users', sa.Column('reauthenticated_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    # Drop reauthenticated_at column
    op.drop_column('users', 'reauthenticated_at')

