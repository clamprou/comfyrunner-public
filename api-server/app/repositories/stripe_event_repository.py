"""Stripe event idempotency repository.

Extracted from `app/database.py` (mechanical refactor; no semantic changes).
"""

from sqlalchemy import text

from app.database import get_db_session
from app.db_models import StripeEvent


def is_stripe_event_processed(event_id: str) -> bool:
    """Check if a Stripe webhook event has already been processed.

    Args:
        event_id: Stripe event ID (e.g., "evt_1234567890")

    Returns:
        True if event has been processed, False otherwise
    """
    with get_db_session() as session:
        event = session.query(StripeEvent).filter(StripeEvent.stripe_event_id == event_id).first()
        return event is not None


def mark_stripe_event_processed(event_id: str) -> None:
    """Mark a Stripe webhook event as processed.

    Args:
        event_id: Stripe event ID (e.g., "evt_1234567890")
    """
    with get_db_session() as session:
        # Use INSERT ... ON CONFLICT DO NOTHING for idempotency
        # Note: Using raw SQL because we need ON CONFLICT, and the column name is 'event_id' in the database
        session.execute(
            text(
                """
                INSERT INTO stripe_events (event_id, processed_at)
                VALUES (:event_id, NOW())
                ON CONFLICT (event_id) DO NOTHING
            """
            ),
            {"event_id": event_id},
        )
        session.commit()


def try_acquire_stripe_event_lock(event_id: str) -> bool:
    """Try to acquire a transaction-scoped advisory lock for a Stripe event."""
    with get_db_session() as session:
        result = session.execute(
            text("SELECT pg_try_advisory_lock(hashtext(:event_id))"),
            {"event_id": event_id},
        )
        return bool(result.scalar())


def release_stripe_event_lock(event_id: str) -> None:
    """Release advisory lock previously acquired for a Stripe event."""
    with get_db_session() as session:
        session.execute(
            text("SELECT pg_advisory_unlock(hashtext(:event_id))"),
            {"event_id": event_id},
        )
        session.commit()

