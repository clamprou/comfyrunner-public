"""
AI service - handles embeddings and prompt summaries.

When the user has selected Custom LLM or OpenAI Models in Settings, prompt summary
is generated locally by the workflow-server (same LLM as prompt generation).
Embeddings are skipped for local LLM (no api-server call); prompt history still
saves the summary and falls back to recent prompts when embeddings are unavailable.
"""

import math
import logging
from typing import List, Optional

import requests

from config.settings import AI_API_BASE_URL, internal_service_auth_headers

logger = logging.getLogger(__name__)


def _is_local_llm_provider() -> bool:
    """True if preferences indicate openai or custom (local) LLM; else platform (api-server)."""
    try:
        from services.preferences_service import uses_platform_llm
        return not uses_platform_llm()
    except Exception:
        return False


def generate_embedding(text: str, user_id: Optional[str] = None) -> Optional[List[float]]:
    """
    Generate embedding for text using api-server API.

    When the user has selected Custom LLM or OpenAI in Settings, we do not call
    the api-server for embeddings (no local embedding model required); returns None.
    Prompt history still works using the summary and falls back to recent prompts.

    Args:
        text: Text to generate embedding for.
        user_id: Optional user ID (passed as X-User-Id header when using platform).

    Returns:
        Embedding vector as list of floats, or None on error or when using local LLM.
    """
    if _is_local_llm_provider():
        return None
    try:
        api_url = f"{AI_API_BASE_URL}/api/embeddings"
        headers = {"Content-Type": "application/json"}
        if user_id:
            headers["X-User-Id"] = user_id
        internal_headers = internal_service_auth_headers()
        if internal_headers:
            headers.update(internal_headers)
        response = requests.post(
            api_url,
            json={"text": text},
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        return result.get("embedding")
    except Exception as e:
        logger.warning("Failed to generate embedding: %s", e)
        return None


def generate_prompt_summary(prompts: List[str], concept: str, user_id: Optional[str] = None) -> Optional[str]:
    """
    Generate summary of prompts. When Custom LLM or OpenAI is selected in Settings,
    uses the same local LLM (no api-server call). Otherwise calls api-server.

    Args:
        prompts: List of prompts to summarize.
        concept: The concept for the prompts.
        user_id: Optional user ID (for api-server when using platform).

    Returns:
        Summary string, or None on error.
    """
    try:
        from ai_agent import _get_llm_config_from_preferences, generate_prompt_summary_via_local_llm
        cfg = _get_llm_config_from_preferences()
        provider = (cfg.get("provider") or "platform").lower()
        if provider in ("openai", "custom"):
            return generate_prompt_summary_via_local_llm(prompts, concept, cfg)
    except Exception as e:
        logger.warning("Local prompt summary failed, not calling api-server: %s", e)
        return None

    try:
        api_url = f"{AI_API_BASE_URL}/api/summarize-prompts"
        headers = {"Content-Type": "application/json"}
        if user_id:
            headers["X-User-Id"] = user_id
        internal_headers = internal_service_auth_headers()
        if internal_headers:
            headers.update(internal_headers)
        response = requests.post(
            api_url,
            json={"prompts": prompts, "concept": concept},
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        return result.get("summary")
    except Exception as e:
        logger.warning("Failed to generate prompt summary: %s", e)
        return None


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Calculate cosine similarity between two vectors.
    
    Args:
        vec1: First vector.
        vec2: Second vector.
        
    Returns:
        Cosine similarity value between -1 and 1.
    """
    if len(vec1) != len(vec2):
        raise ValueError("Vectors must have the same length")
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = math.sqrt(sum(a * a for a in vec1))
    magnitude2 = math.sqrt(sum(a * a for a in vec2))
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    return dot_product / (magnitude1 * magnitude2)
