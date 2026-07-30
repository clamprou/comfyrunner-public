"""Map internal/provider errors to user-safe workflow execution messages."""

import logging
from typing import Union

logger = logging.getLogger(__name__)

PLATFORM_UNAVAILABLE = (
    "AI services are temporarily unavailable. Please try again later. "
    "If this continues, contact support."
)

OWN_LLM_UNAVAILABLE = (
    "Could not reach your configured LLM. "
    "Please verify your Base URL, API key, and model in Settings → AI Prompt Generation."
)

USER_LIMIT_PREFIXES = (
    "free trial limit reached",
    "monthly execution limit reached",
)

# Errors raised by the local/BYOK LLM path in ai_agent.py — keep them user-facing.
OWN_LLM_ERROR_MARKERS = (
    "llm endpoint",
    "llm configuration",
    "settings → ai prompt generation",
    "settings -> ai prompt generation",
    "custom llm endpoint provider",
    "openai models provider",
)


def is_user_limit_message(message: str) -> bool:
    lowered = (message or "").lower()
    return any(lowered.startswith(prefix) for prefix in USER_LIMIT_PREFIXES)


def _uses_platform_llm() -> bool:
    """Best-effort check; default to platform if preferences cannot be read."""
    try:
        from services.preferences_service import uses_platform_llm

        return uses_platform_llm()
    except Exception:
        return True


def _is_own_llm_error(lowered: str) -> bool:
    return any(marker in lowered for marker in OWN_LLM_ERROR_MARKERS)


def _unavailable_message() -> str:
    """Blame platform AI only when the user is actually using it."""
    if _uses_platform_llm():
        return PLATFORM_UNAVAILABLE
    return OWN_LLM_UNAVAILABLE


def sanitize_execution_error(
    error: Union[Exception, str],
    *,
    log_context: str = None,
) -> str:
    """
    Return a message safe to show in the desktop UI. Logs the original error.

    When the user configured OpenAI or a custom LLM endpoint, do not report
    platform outages — point them at their Settings configuration instead.
    """
    raw = str(error) if error is not None else ""
    if log_context:
        logger.error("%s: %s", log_context, raw)
    elif raw:
        logger.error("Workflow execution error: %s", raw)

    if not raw:
        return _unavailable_message()

    if "cancelled" in raw.lower():
        return raw

    if is_user_limit_message(raw):
        return raw

    lowered = raw.lower()
    if "comfyui appears to be offline" in lowered or "connection refused" in lowered:
        return raw

    # Local/BYOK LLM already produced a clear Settings-oriented message — keep it.
    if _is_own_llm_error(lowered):
        return raw

    platform_patterns = (
        "insufficient_quota",
        "exceeded your current quota",
        "billing",
        "balance",
        "credit",
        "payment required",
        "invalid_api_key",
        "incorrect api key",
        "openai",
        "ai agent returned http error 500",
        "ai agent returned http error 502",
        "ai agent returned http error 503",
        "failed to generate prompts",
        "api url:",
        "response:",
    )
    if any(pattern in lowered for pattern in platform_patterns):
        return _unavailable_message()

    if "failed to connect to ai agent" in lowered or "timed out after 30 seconds" in lowered:
        if not _uses_platform_llm():
            return OWN_LLM_UNAVAILABLE
        return (
            "Could not reach the AI service. Check your internet connection and try again."
        )

    return _unavailable_message()
