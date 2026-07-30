"""add_plan_column_to_users

Revision ID: 388e057beade
Revises: 82ccb9517a15
Create Date: 2026-01-19 19:45:40.486138

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '388e057beade'
down_revision = '82ccb9517a15'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add plan column to users table
    op.add_column('users', sa.Column('plan', sa.String(), nullable=True))
    
    # Create index on plan column for faster access checks
    op.create_index('ix_users_plan', 'users', ['plan'])
    
    # Migrate existing data: populate plan from active subscriptions
    # Users with active subscriptions get their plan, others remain NULL (trial)
    op.execute("""
        UPDATE users
        SET plan = (
            SELECT s.plan
            FROM subscriptions s
            WHERE s.user_id = users.id
              AND s.status = 'active'
            ORDER BY s.created_at DESC
            LIMIT 1
        )
        WHERE EXISTS (
            SELECT 1
            FROM subscriptions s
            WHERE s.user_id = users.id
              AND s.status = 'active'
        )
    """)


def downgrade() -> None:
    # Drop index first
    op.drop_index('ix_users_plan', table_name='users')
    
    # Drop plan column
    op.drop_column('users', 'plan')

