"""add_terms_privacy_acceptance_fields

Revision ID: 6ffe274666a7
Revises: f98c3f094103
Create Date: 2026-01-10 14:24:31.833204

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6ffe274666a7'
down_revision = 'f98c3f094103'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add terms_accepted_at and privacy_accepted_at columns to users table
    op.add_column('users', sa.Column('terms_accepted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('privacy_accepted_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    # Remove the columns
    op.drop_column('users', 'privacy_accepted_at')
    op.drop_column('users', 'terms_accepted_at')

