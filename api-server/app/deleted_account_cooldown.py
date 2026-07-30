"""Deleted account cooldown: hash-based check to prevent re-registration abuse.

No PII is stored; only HMAC hashes (with pepper) and cooldown end time.
"""

from __future__ import annotations

import hmac
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.config import settings
from app.repositories import deleted_account_cooldown_repository


def _get_pepper() -> bytes:
    """Pepper for HMAC; from DELETED_IDENTITY_PEPPER or derived from JWT_SECRET."""
    if getattr(settings, "deleted_identity_pepper", None):
        return settings.deleted_identity_pepper.encode("utf-8")
    return hmac.new(
        settings.jwt_secret.encode("utf-8"),
        b"deleted_identity_cooldown",
        hashlib.sha256,
    ).hexdigest().encode("utf-8")


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _hash_email(email: str) -> str:
    """HMAC-SHA256 of normalized email with pepper. No PII stored."""
    normalized = _normalize_email(email)
    canonical = f"email:{normalized}"
    return hmac.new(_get_pepper(), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def add_cooldown_for_email(email: str) -> None:
    """Record that this email's account was deleted; cooldown applies for configured days."""
    identity_hash = _hash_email(email)
    cooldown_ends_at = datetime.now(timezone.utc) + timedelta(
        days=settings.deleted_account_cooldown_days
    )
    deleted_account_cooldown_repository.add_cooldown(identity_hash, cooldown_ends_at)


def is_email_on_cooldown(email: str) -> Optional[datetime]:
    """Return cooldown_ends_at (UTC) if this email is on cooldown, else None."""
    identity_hash = _hash_email(email)
    return deleted_account_cooldown_repository.get_active_cooldown(identity_hash)
