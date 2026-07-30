"""Small in-process Stripe metadata cache.

Why this exists:
- Stripe price metadata is used in multiple hot paths (subscription status + execution gating).
- Calling Stripe on every request adds latency and can cause rate limiting.

This cache is intentionally simple:
- In-memory, per-process
- TTL-based
- Best-effort (falls back to None on errors)
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Optional

import stripe

from app.config import settings

logger = logging.getLogger(__name__)

_DEFAULT_TTL_SECONDS = 300  # 5 minutes
_lock = threading.Lock()
_price_metadata_cache: dict[str, tuple[float, dict[str, str]]] = {}


def _get_stripe_api_key() -> str:
    return settings.stripe_secret_key or os.getenv("STRIPE_SECRET_KEY", "")


def get_price_metadata(
    price_id: str,
    *,
    ttl_seconds: int = _DEFAULT_TTL_SECONDS,
    force_refresh: bool = False,
) -> Optional[dict[str, str]]:
    """Return Stripe Price.metadata for a given price_id (cached)."""
    if not price_id:
        return None

    now = time.monotonic()

    with _lock:
        if not force_refresh:
            cached = _price_metadata_cache.get(price_id)
            if cached and cached[0] > now:
                return cached[1]

    api_key = _get_stripe_api_key()
    if not api_key:
        logger.warning("Stripe API key not configured; cannot retrieve price metadata")
        return None

    # stripe.api_key is a global; set it best-effort just-in-time.
    stripe.api_key = api_key

    try:
        price = stripe.Price.retrieve(price_id)
        metadata = dict(price.get("metadata") or {})
    except Exception as e:
        logger.warning(f"Error retrieving Stripe price {price_id}: {e}")
        return None

    with _lock:
        _price_metadata_cache[price_id] = (now + max(1, int(ttl_seconds)), metadata)

    return metadata


def get_monthly_workflow_limit(price_id: str) -> Optional[int]:
    """Read monthly_workflow_limit from Stripe price metadata (cached)."""
    metadata = get_price_metadata(price_id)
    if not metadata:
        return None

    raw = metadata.get("monthly_workflow_limit")
    if raw is None:
        return None

    try:
        return int(raw)
    except (ValueError, TypeError):
        logger.warning(f"Invalid monthly_workflow_limit in Stripe price metadata: {raw!r}")
        return None

