"""Map internal/provider errors to user-safe messages."""

import logging
from typing import Union

logger = logging.getLogger(__name__)

PLATFORM_UNAVAILABLE = (
    "AI services are temporarily unavailable. Please try again later. "
    "If this continues, contact support."
)

USER_LIMIT_PREFIXES = (
    "free trial limit reached",
    "monthly execution limit reached",
)


def is_user_limit_message(message: str) -> bool:
    lowered = (message or "").lower()
    return any(lowered.startswith(prefix) for prefix in USER_LIMIT_PREFIXES)


def sanitize_error_for_user(error: Union[Exception, str], *, log_context: str = None) -> str:
    """
    Return a safe message for API clients. Logs the original error server-side.
    """
    raw = str(error) if error is not None else ""
    if log_context:
        logger.error("%s: %s", log_context, raw)
    else:
        logger.error("Internal error: %s", raw)

    if is_user_limit_message(raw):
        return raw

    lowered = raw.lower()
    platform_patterns = (
        "insufficient_quota",
        "exceeded your current quota",
        "billing",
        "balance",
        "credit",
        "payment required",
        "account is not active",
        "invalid_api_key",
        "incorrect api key",
        "openai",
        "failed to generate prompts",
        "failed to generate summary",
        "failed to generate embedding",
    )
    if any(pattern in lowered for pattern in platform_patterns):
        return PLATFORM_UNAVAILABLE

    return PLATFORM_UNAVAILABLE
