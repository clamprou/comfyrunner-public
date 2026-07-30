"""add_deleted_at_to_users

Revision ID: ed370f488e75
Revises: 388e057beade
Create Date: 2026-01-20 14:49:00.320563

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ed370f488e75'
down_revision = '388e057beade'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add deleted_at column to users table for soft deletion
    op.add_column('users', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    
    # Create index on deleted_at for efficient queries
    op.create_index('ix_users_deleted_at', 'users', ['deleted_at'])


def downgrade() -> None:
    # Drop index first
    op.drop_index('ix_users_deleted_at', table_name='users')
    
    # Drop deleted_at column
    op.drop_column('users', 'deleted_at')

