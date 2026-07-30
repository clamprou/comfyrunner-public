"""add_user_auth_providers_table

Revision ID: 839acdc548e0
Revises: 0d0752d17c01
Create Date: 2026-01-20 20:41:13.562826

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '839acdc548e0'
down_revision = '0d0752d17c01'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create user_auth_providers table
    op.create_table(
        'user_auth_providers',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('provider_user_id', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'provider', name='uq_user_provider')
    )
    op.create_index('ix_user_auth_providers_user_provider', 'user_auth_providers', ['user_id', 'provider'], unique=False)
    op.create_index(op.f('ix_user_auth_providers_provider'), 'user_auth_providers', ['provider'], unique=False)
    op.create_index(op.f('ix_user_auth_providers_user_id'), 'user_auth_providers', ['user_id'], unique=False)
    
    # Populate existing data: migrate hashed_password and OAuth users to auth_providers
    # Users with hashed_password -> "password" provider
    op.execute("""
        INSERT INTO user_auth_providers (id, user_id, provider, provider_user_id, created_at)
        SELECT 
            md5(random()::text || clock_timestamp()::text)::uuid::text,
            id,
            'password',
            NULL,
            created_at
        FROM users
        WHERE hashed_password IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM user_auth_providers WHERE user_id = users.id AND provider = 'password'
        )
    """)
    
    # Users without hashed_password (OAuth users) -> "google" provider
    # This is an assumption - we mark existing OAuth users as Google
    # In production, you might want to review this logic
    op.execute("""
        INSERT INTO user_auth_providers (id, user_id, provider, provider_user_id, created_at)
        SELECT 
            md5(random()::text || clock_timestamp()::text)::uuid::text,
            id,
            'google',
            NULL,
            created_at
        FROM users
        WHERE hashed_password IS NULL
        AND email_verified = true
        AND NOT EXISTS (
            SELECT 1 FROM user_auth_providers WHERE user_id = users.id AND provider = 'google'
        )
    """)


def downgrade() -> None:
    op.drop_index(op.f('ix_user_auth_providers_user_id'), table_name='user_auth_providers')
    op.drop_index(op.f('ix_user_auth_providers_provider'), table_name='user_auth_providers')
    op.drop_index('ix_user_auth_providers_user_provider', table_name='user_auth_providers')
    op.drop_table('user_auth_providers')

