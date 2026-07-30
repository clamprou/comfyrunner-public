"""Database session/engine utilities (SQLAlchemy).

This module intentionally stays small. Domain-specific data access lives in:
- `app/repositories/user_repository.py`
- `app/repositories/subscription_repository.py`
- `app/repositories/usage_repository.py`
- `app/repositories/stripe_event_repository.py`
"""

import logging
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

from app.config import settings
from app.db_models import Base

logger = logging.getLogger(__name__)


def validate_database_url(url: str) -> None:
    """Validate that the database URL is properly formatted."""
    if not url or not url.strip():
        raise ValueError(
            "DATABASE_URL is empty or not set. "
            "Please set DATABASE_URL in your .env file or environment variables. "
            "Format: postgresql://user:password@host:port/database"
        )

    try:
        parsed = make_url(url)

        # Check for common issues
        if not parsed.port:
            # Show a safe version of the URL (hide password)
            safe_url = url.split("@")[0] + "@" + url.split("@")[1] if "@" in url else url
            safe_url = safe_url.replace(parsed.password or "", "***") if parsed.password else safe_url
            raise ValueError(
                f"Database URL is missing port number.\n"
                f"Your URL (password hidden): {safe_url}\n"
                f"Expected format: postgresql://user:password@host:port/database\n"
                f"Example: postgresql://postgres:password@localhost:5432/comfyrunner\n"
                f"For Supabase: postgresql://postgres:password@db.project.supabase.co:5432/postgres?sslmode=require"
            )
        if not parsed.database:
            raise ValueError(
                "Database URL is missing database name. "
                "Format: postgresql://user:password@host:port/database"
            )
    except ValueError:
        # Re-raise ValueError as-is
        raise
    except Exception as e:
        # Show a safe version of the URL for debugging
        safe_url = (
            url.split("@")[0] + "@***"
            if "@" in url
            else url[:50] + "..."
            if len(url) > 50
            else url
        )
        raise ValueError(
            f"Invalid database URL format: {str(e)}\n"
            f"Your URL (password hidden): {safe_url}\n"
            f"Expected format: postgresql://user:password@host:port/database\n"
            f"Example: postgresql://postgres:password@localhost:5432/comfyrunner"
        ) from e


# Validate the database URL
try:
    validate_database_url(settings.database_url)
except ValueError as e:
    logger.error("=" * 80)
    logger.error("DATABASE CONFIGURATION ERROR")
    logger.error("=" * 80)
    logger.error(str(e))
    logger.error("=" * 80)
    logger.error("To fix this:")
    logger.error("1. Check your .env file in the api-server directory")
    logger.error("2. Ensure DATABASE_URL is set with format: postgresql://user:password@host:port/database")
    logger.error("3. For local development: postgresql://postgres:postgres@localhost:5432/comfyrunner")
    logger.error("4. For Supabase: postgresql://postgres:password@db.project.supabase.co:5432/postgres?sslmode=require")
    logger.error("=" * 80)
    raise


# Create engine with connection pooling
# Supabase connection strings include SSL parameters in the URL (e.g., ?sslmode=require)
# SQLAlchemy will automatically use these parameters
# Note: Supabase uses IPv6 by default, but psycopg2 will try both IPv4 and IPv6
# If you have IPv6 connectivity issues, you can force IPv4 by using connect_args
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Verify connections before using
    echo=False,  # Set to True for SQL query logging
    # SSL is handled via connection string parameters (sslmode=require for Supabase)
    # To force IPv4 (if IPv6 is causing issues), uncomment the line below:
    # connect_args={"host": settings.database_url.split("@")[1].split(":")[0] if "@" in settings.database_url else None}
    # Note: For IPv6 issues, consider using Supabase's connection pooler (port 6543) or IPv4 add-on
    connect_args={},  # Additional connection args can be added here if needed
)


# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Initialize database and create tables if they don't exist.

    Note: This function is no longer called automatically at module import.
    Use Alembic migrations instead: `alembic upgrade head`
    """
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        logger.error("This might be due to:")
        logger.error("1. Network connectivity issues")
        logger.error("2. Supabase IP allowlist restrictions (check Settings > Database > Connection Pooling)")
        logger.error("3. Incorrect DATABASE_URL in .env file")
        logger.error("4. Database server not accessible")
        raise


@contextmanager
def get_db_session():
    """Context manager for database sessions."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
