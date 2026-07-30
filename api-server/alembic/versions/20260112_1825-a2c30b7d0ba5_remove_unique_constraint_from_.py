"""remove_unique_constraint_from_subscriptions_user_id

Revision ID: a2c30b7d0ba5
Revises: 6ffe274666a7
Create Date: 2026-01-12 18:25:08.719615

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a2c30b7d0ba5'
down_revision = '6ffe274666a7'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Remove unique constraint from subscriptions.user_id to allow multiple subscriptions per user (historical records)
    # Drop the unique index on user_id
    op.drop_index('ix_subscriptions_user_id', table_name='subscriptions')
    # Recreate the index without unique constraint
    op.create_index('ix_subscriptions_user_id', 'subscriptions', ['user_id'], unique=False)


def downgrade() -> None:
    # Restore unique constraint (drop non-unique index and recreate as unique)
    op.drop_index('ix_subscriptions_user_id', table_name='subscriptions')
    op.create_index('ix_subscriptions_user_id', 'subscriptions', ['user_id'], unique=True)

