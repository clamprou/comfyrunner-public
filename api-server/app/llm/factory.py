"""Factory to create LLM client instances based on configuration."""

from typing import Optional

from app.config import settings
from app.llm.base import LLMClient
from app.llm.openai_client import OpenAIClient


_llm_client: LLMClient = None


def get_llm_client() -> LLMClient:
    """
    Get the platform-default LLM client (singleton, uses server API key).
    """
    global _llm_client

    if _llm_client is None:
        provider = settings.ai_provider.lower()

        if provider in ("openai", "openai-compatible"):
            _llm_client = OpenAIClient()
        else:
            raise ValueError(f"Unknown AI provider: {provider}")

    return _llm_client


def get_user_llm_client(
    api_key: str,
    base_url: Optional[str] = None,
) -> LLMClient:
    """
    Create a *per-request* LLM client using the user's own API key.

    Not cached — each call creates a fresh client because different users
    have different keys.  The cost is negligible (no network call at
    construction time).
    """
    return OpenAIClient(api_key=api_key, base_url=base_url)

