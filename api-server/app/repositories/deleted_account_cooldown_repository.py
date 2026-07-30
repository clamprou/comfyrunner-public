"""Repository for deleted account cooldown (hashed identities)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.database import get_db_session
from app.db_models import DeletedAccountCooldown


def add_cooldown(identity_hash: str, cooldown_ends_at: datetime) -> None:
    """Insert or upsert a cooldown for the given identity hash. Resets cooldown on re-deletion."""
    with get_db_session() as session:
        existing = (
            session.query(DeletedAccountCooldown)
            .filter(DeletedAccountCooldown.identity_hash == identity_hash)
            .first()
        )
        if existing:
            existing.cooldown_ends_at = cooldown_ends_at
            existing.created_at = datetime.now(timezone.utc)
        else:
            session.add(
                DeletedAccountCooldown(
                    identity_hash=identity_hash,
                    cooldown_ends_at=cooldown_ends_at,
                )
            )
        session.commit()


def get_active_cooldown(identity_hash: str) -> Optional[datetime]:
    """Return cooldown_ends_at if the identity is currently on cooldown, else None."""
    now = datetime.now(timezone.utc)
    with get_db_session() as session:
        row = (
            session.query(DeletedAccountCooldown)
            .filter(
                DeletedAccountCooldown.identity_hash == identity_hash,
                DeletedAccountCooldown.cooldown_ends_at > now,
            )
            .first()
        )
        return row.cooldown_ends_at if row else None
