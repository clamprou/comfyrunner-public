"""enable_rls_on_public_tables

Revision ID: d4e5f6a7b8c9
Revises: c7d8e9f0a1b2
Create Date: 2026-02-20

Enables Row Level Security (RLS) on all public tables exposed to PostgREST
to satisfy Supabase Security Advisor. Tables are only accessed by the API
server via direct PostgreSQL connection (which bypasses RLS). Enabling RLS
blocks access from PostgREST/Supabase REST API (anon/authenticated roles)
unless explicit policies are added - we add none, so tables remain backend-only.
"""
from alembic import op

# Tables in public schema that need RLS per Supabase Security Advisor
PUBLIC_TABLES = (
    "user_auth_providers",
    "deleted_account_cold_storage_pending",
    "deleted_account_cooldown",
    "feedback",
    "alembic_version",
    "stripe_events",
    "users",
    "subscriptions",
    "usage",
)

revision = "d4e5f6a7b8c9"
down_revision = "c7d8e9f0a1b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable RLS only on tables that exist (handles schema variations)
    for table in PUBLIC_TABLES:
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = '{table}'
                ) THEN
                    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', '{table}');
                END IF;
            END $$;
            """
        )


def downgrade() -> None:
    for table in reversed(PUBLIC_TABLES):
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = '{table}'
                ) THEN
                    EXECUTE format('ALTER TABLE public.%I DISABLE ROW LEVEL SECURITY', '{table}');
                END IF;
            END $$;
            """
        )
