"""replace_cancel_at_period_end_with_cancel_at

Revision ID: 82ccb9517a15
Revises: a2c30b7d0ba5
Create Date: 2026-01-14 00:33:54.565275

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '82ccb9517a15'
down_revision = 'a2c30b7d0ba5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add cancel_at column (nullable DateTime)
    op.add_column('subscriptions', sa.Column('cancel_at', sa.DateTime(timezone=True), nullable=True))
    
    # Migrate existing data: if cancel_at_period_end is True and status is 'active',
    # set cancel_at to current_period_end
    op.execute("""
        UPDATE subscriptions
        SET cancel_at = current_period_end
        WHERE cancel_at_period_end = TRUE
        AND status = 'active'
        AND current_period_end IS NOT NULL
    """)
    
    # Drop cancel_at_period_end column
    op.drop_column('subscriptions', 'cancel_at_period_end')


def downgrade() -> None:
    # Add cancel_at_period_end column back
    op.add_column('subscriptions', sa.Column('cancel_at_period_end', sa.Boolean(), nullable=False, server_default='false'))
    
    # Migrate data back: if cancel_at is not NULL and status is 'active',
    # set cancel_at_period_end to True
    op.execute("""
        UPDATE subscriptions
        SET cancel_at_period_end = TRUE
        WHERE cancel_at IS NOT NULL
        AND status = 'active'
    """)
    
    # Drop cancel_at column
    op.drop_column('subscriptions', 'cancel_at')

