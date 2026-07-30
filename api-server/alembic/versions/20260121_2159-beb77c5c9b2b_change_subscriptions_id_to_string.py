"""change_subscriptions_id_to_string

Revision ID: beb77c5c9b2b
Revises: 839acdc548e0
Create Date: 2026-01-21 21:59:08.254311

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'beb77c5c9b2b'
down_revision = '839acdc548e0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Change subscriptions.id from Integer to String (UUID)
    # Drop the default (autoincrement sequence) first
    op.execute("ALTER TABLE subscriptions ALTER COLUMN id DROP DEFAULT")
    
    # Drop the sequence if it exists (created by autoincrement)
    op.execute("DROP SEQUENCE IF EXISTS subscriptions_id_seq CASCADE")
    
    # Convert existing integer IDs to strings and change column type
    op.execute("""
        ALTER TABLE subscriptions 
        ALTER COLUMN id TYPE VARCHAR USING id::text
    """)


def downgrade() -> None:
    # Change subscriptions.id back from String to Integer
    # Note: This will fail if there are non-numeric string IDs
    op.execute("""
        ALTER TABLE subscriptions 
        ALTER COLUMN id TYPE INTEGER USING CASE 
            WHEN id ~ '^[0-9]+$' THEN id::integer 
            ELSE NULL 
        END
    """)

