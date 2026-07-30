"""
LLM routes - utilities for testing LLM connections from the local workflow-server.

This is used by the desktop Settings UI for:
- OpenAI models (remote)
- Custom OpenAI-compatible endpoints (e.g. Ollama, LM Studio)
"""

from typing import Optional

import logging
import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel


logger = logging.getLogger(__name__)

router = APIRouter()


class LlmTestConnectionRequest(BaseModel):
    provider: str  # "openai" | "custom"
    base_url: Optional[str] = None  # required for custom
    api_key: Optional[str] = None  # required for openai
    model: Optional[str] = None


@router.post("/llm/test-connection")
def test_llm_connection(body: LlmTestConnectionRequest):
    """
    Test connectivity to an LLM endpoint from the local workflow-server.

    - For provider == "custom": base_url must point to an OpenAI-compatible API
      (e.g. Ollama: http://localhost:11434). We will call /v1/chat/completions.
    - For provider == "openai": api_key must be provided; base_url is optional
      and defaults to https://api.openai.com/v1.
    """
    provider = body.provider.lower().strip()

    if provider == "custom":
        if not body.base_url or not body.base_url.strip():
            raise HTTPException(status_code=400, detail="base_url is required for custom provider")
        return _test_custom_llm(body.base_url.strip(), body.model, body.api_key)

    if provider == "openai":
        if not body.api_key or not body.api_key.strip():
            raise HTTPException(status_code=400, detail="api_key is required for OpenAI provider")
        base_url = (body.base_url or "https://api.openai.com/v1").strip()
        return _test_openai_llm(base_url, body.model, body.api_key.strip())

    raise HTTPException(status_code=400, detail=f"Unknown provider '{body.provider}'. Expected 'openai' or 'custom'.")


def _build_chat_url(base_url: str) -> str:
    """
    Build a chat completions URL from a base URL that may or may not include /v1.

    Examples:
    - http://localhost:11434           -> http://localhost:11434/v1/chat/completions
    - http://localhost:11434/v1        -> http://localhost:11434/v1/chat/completions
    - https://api.openai.com/v1        -> https://api.openai.com/v1/chat/completions
    """
    base = base_url.rstrip("/")
    if "/v1" in base:
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"


def _test_custom_llm(base_url: str, model: Optional[str], api_key: Optional[str]):
    url = _build_chat_url(base_url)

    headers = {"Content-Type": "application/json"}
    if api_key and api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"

    payload = {
        "model": model or "llama3.2",
        "messages": [
            {"role": "system", "content": "You are a connection tester and must reply with a short sentence."},
            {"role": "user", "content": "Please respond with a very short confirmation message."},
        ],
        "max_tokens": 16,
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if not isinstance(data, dict) or "choices" not in data:
            logger.warning("Custom LLM response has unexpected format: %s", data)
            raise HTTPException(
                status_code=502,
                detail="Endpoint responded but format was not recognized as OpenAI-compatible (missing 'choices').",
            )

        return {"ok": True, "provider": "custom", "base_url": base_url, "model": model or "llama3.2"}

    except requests.exceptions.RequestException as e:
        logger.error("Custom LLM connection failed: %s", e)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to reach custom LLM endpoint at {url}: {e}",
        ) from e
    except ValueError as e:
        # JSON decoding error
        logger.error("Custom LLM returned invalid JSON: %s", e)
        raise HTTPException(
            status_code=502,
            detail="Custom LLM endpoint returned invalid JSON.",
        ) from e


def _test_openai_llm(base_url: str, model: Optional[str], api_key: str):
    url = _build_chat_url(base_url)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": model or "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "You are a connection tester and must reply with a short sentence."},
            {"role": "user", "content": "Please respond with a very short confirmation message."},
        ],
        "max_tokens": 16,
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if not isinstance(data, dict) or "choices" not in data:
            logger.warning("OpenAI-compatible response has unexpected format: %s", data)
            raise HTTPException(
                status_code=502,
                detail="OpenAI endpoint responded but format was not recognized as OpenAI-compatible (missing 'choices').",
            )

        return {"ok": True, "provider": "openai", "base_url": base_url, "model": model or "gpt-4o-mini"}

    except requests.exceptions.RequestException as e:
        logger.error("OpenAI connection failed: %s", e)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to reach OpenAI endpoint at {url}: {e}",
        ) from e
    except ValueError as e:
        logger.error("OpenAI endpoint returned invalid JSON: %s", e)
        raise HTTPException(
            status_code=502,
            detail="OpenAI endpoint returned invalid JSON.",
        ) from e

