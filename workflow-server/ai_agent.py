"""
AI Agent module for generating prompts for multi-clip workflows.

When using **Platform AI (Default)**, it delegates to the remote api-server
(`/api/generate-prompts`). When the user selects **OpenAI Models** or
**Custom LLM Endpoint** in the desktop Settings, prompt generation is handled
locally by the workflow-server using the configured OpenAI/OpenAI-compatible
endpoint, and the api-server is not called.
"""
import os
import json
import re
import requests
import logging
from typing import List, Optional, Dict, Any

from services.preferences_service import get_preferences
from config.settings import internal_service_auth_headers
from utils.user_errors import is_user_limit_message, sanitize_execution_error


# Configure logging
logger = logging.getLogger(__name__)

# API configuration - can be overridden via environment variable
# Check both AI_API_BASE_URL and VITE_API_BASE_URL (for consistency with frontend)
AI_API_BASE_URL = os.getenv("AI_API_BASE_URL") or os.getenv("VITE_API_BASE_URL") or "http://localhost:8001"


def _get_llm_config_from_preferences() -> Dict[str, Any]:
    """
    Read LLM configuration from workflow-server preferences.

    Expected keys (from desktop Settings):
    - llmProvider: "platform" | "openai" | "custom"
    - llmBaseUrl: base URL for custom/OpenAI-compatible endpoints
    - llmModel: optional model name override
    - llmApiKey: optional API key (required for OpenAI provider)
    """
    try:
        prefs = get_preferences() or {}
    except Exception as e:
        logger.warning("Failed to load preferences; defaulting to platform AI: %s", e)
        return {"provider": "platform", "base_url": None, "model": None, "api_key": None}

    provider = prefs.get("llmProvider") or "platform"
    base_url = prefs.get("llmBaseUrl")
    model = prefs.get("llmModel")
    api_key = prefs.get("llmApiKey")

    return {
        "provider": str(provider).lower().strip() if isinstance(provider, str) else "platform",
        "base_url": base_url.strip() if isinstance(base_url, str) and base_url.strip() else None,
        "model": model.strip() if isinstance(model, str) and model.strip() else None,
        "api_key": api_key.strip() if isinstance(api_key, str) and api_key.strip() else None,
    }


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


def _parse_prompts_from_response(response: str, expected_count: int) -> List[str]:
    """
    Parse prompts from LLM response.
    Mirrors the parsing logic used in api-server's routes_prompts.
    """
    # Try to extract JSON array first
    json_match = re.search(r"\[.*?\]", response, re.DOTALL)
    if json_match:
        try:
            prompts = json.loads(json_match.group(0))
            if isinstance(prompts, list) and all(isinstance(p, str) for p in prompts):
                return prompts
        except json.JSONDecodeError:
            pass

    # Try to extract from numbered list (1. prompt, 2. prompt, etc.)
    numbered_pattern = r"(?:^|\n)\s*(?:\d+[\.\)]|\-|\*)\s*(.+?)(?=\n\s*(?:\d+[\.\)]|\-|\*)|\n\n|$)"
    matches = re.findall(numbered_pattern, response, re.MULTILINE)
    if matches and len(matches) >= expected_count:
        return [m.strip() for m in matches[:expected_count]]

    # Try to extract from lines (one prompt per line)
    lines = [line.strip() for line in response.split("\n") if line.strip()]
    # Filter out lines that look like metadata or instructions
    prompts = [line for line in lines if not line.lower().startswith(("example", "format", "requirements", "note:"))]
    if prompts and len(prompts) >= expected_count:
        return prompts[:expected_count]

    # Fallback: split by common delimiters
    for delimiter in ["\n\n", "|", ";"]:
        parts = [p.strip() for p in response.split(delimiter) if p.strip()]
        if len(parts) >= expected_count:
            return parts[:expected_count]

    # Last resort: return the whole response as a single prompt (will be handled by caller)
    return [response.strip()] if response.strip() else []


def _api_error_detail_from_response(response: requests.Response) -> Optional[str]:
    try:
        body = response.json()
        detail = body.get("detail")
        if isinstance(detail, str) and detail.strip():
            return detail.strip()
    except Exception:
        pass
    return None


def _raise_user_facing_api_error(response: requests.Response, api_url: str) -> None:
    status_code = response.status_code
    detail = _api_error_detail_from_response(response)
    logger.error(
        "AI agent returned HTTP error %s. API URL: %s. Response: %s",
        status_code,
        api_url,
        (response.text or "")[:500],
    )
    if detail and is_user_limit_message(detail):
        raise RuntimeError(detail)
    if detail:
        raise RuntimeError(detail)
    raise RuntimeError(
        sanitize_execution_error(
            f"AI agent returned HTTP error {status_code}",
            log_context="ai_agent_http_error",
        )
    )


def _generate_prompts_via_api_server(
    concept: str,
    numberOfClips: int,
    previous_prompts: Optional[List[str]],
    previous_summaries: Optional[List[str]],
    user_id: Optional[str],
) -> List[str]:
    """
    Legacy/platform path: call remote api-server /api/generate-prompts.
    """
    api_url = f"{AI_API_BASE_URL}/api/generate-prompts"
    payload: Dict[str, Any] = {
        "concept": concept.strip(),
        "number_of_clips": numberOfClips,
    }

    # Prefer summaries over full prompts for efficiency
    if previous_summaries:
        payload["previous_summaries"] = previous_summaries
    elif previous_prompts:
        payload["previous_prompts"] = previous_prompts

    logger.debug("=" * 80)
    logger.debug("AI AGENT REQUEST - Sending to Platform AI agent (api-server)")
    logger.debug("=" * 80)
    logger.debug(f"API URL: {api_url}")
    logger.debug("Request Method: POST")
    logger.debug("Request Payload (JSON):")
    logger.debug(json.dumps(payload, indent=2))
    logger.debug("Request Headers: Content-Type: application/json")
    logger.debug("Timeout: 30 seconds")
    logger.debug("=" * 80)

    logger.info("Requesting prompts from Platform AI agent: %s", api_url)

    try:
        headers = {"Content-Type": "application/json"}
        if user_id:
            headers["X-User-Id"] = user_id
        internal_headers = internal_service_auth_headers()
        if internal_headers:
            headers.update(internal_headers)

        response = requests.post(api_url, json=payload, headers=headers, timeout=30)

        logger.debug("=" * 80)
        logger.debug("AI AGENT RESPONSE - Received from Platform AI agent")
        logger.debug("=" * 80)
        logger.debug("Response Status Code: %s", response.status_code)
        logger.debug("Response Headers: %s", dict(response.headers))
        try:
            response_json = response.json()
            logger.debug("Response Body (JSON):")
            logger.debug(json.dumps(response_json, indent=2))
        except Exception:
            logger.debug("Response Body (Raw): %s", response.text[:500])
        logger.debug("=" * 80)

        response.raise_for_status()

        try:
            result = response.json()
        except ValueError as e:
            raise RuntimeError(
                f"AI agent returned invalid JSON response. "
                f"Response status: {response.status_code}, "
                f"Response text: {response.text[:200]}"
            ) from e

        prompts = result.get("prompts", [])

        if not prompts:
            raise RuntimeError(f"AI agent returned empty prompts list. Response: {result}")

        if not isinstance(prompts, list):
            raise RuntimeError(
                f"AI agent returned invalid prompts format. Expected list, got {type(prompts)}. Response: {result}"
            )

        if len(prompts) != numberOfClips:
            raise RuntimeError(
                f"AI agent returned incorrect number of prompts. "
                f"Expected {numberOfClips}, got {len(prompts)}. Prompts: {prompts}"
            )

        if not all(isinstance(p, str) and p.strip() for p in prompts):
            raise RuntimeError(
                "AI agent returned invalid prompt format. "
                "All prompts must be non-empty strings. "
                f"Prompts: {prompts}"
            )

        logger.info("Successfully generated %s prompts from Platform AI agent", len(prompts))
        return prompts

    except requests.exceptions.ConnectionError as e:
        error_msg = (
            f"Failed to connect to AI agent at {AI_API_BASE_URL}. "
            f"Please ensure the api-server is running and accessible. "
            f"Error: {str(e)}"
        )
        logger.error(error_msg)
        raise ConnectionError(
            sanitize_execution_error(error_msg, log_context="ai_agent_connection")
        ) from e

    except requests.exceptions.Timeout as e:
        error_msg = (
            "Request to AI agent timed out after 30 seconds. "
            f"API URL: {api_url}. Error: {str(e)}"
        )
        logger.error(error_msg)
        raise ConnectionError(
            sanitize_execution_error(error_msg, log_context="ai_agent_timeout")
        ) from e

    except requests.exceptions.HTTPError as e:
        _raise_user_facing_api_error(response, api_url)

    except requests.exceptions.RequestException as e:
        error_msg = f"Request to AI agent failed. API URL: {api_url}. Error: {str(e)}"
        logger.error(error_msg)
        raise ConnectionError(
            sanitize_execution_error(error_msg, log_context="ai_agent_request")
        ) from e


def _generate_prompts_via_local_llm(
    concept: str,
    numberOfClips: int,
    previous_prompts: Optional[List[str]],
    previous_summaries: Optional[List[str]],
    llm_config: Dict[str, Any],
) -> List[str]:
    """
    Local/BYOK path: call OpenAI or OpenAI-compatible endpoint directly from workflow-server.
    """
    provider = llm_config.get("provider") or "platform"
    base_url = llm_config.get("base_url")
    model = llm_config.get("model")
    api_key = llm_config.get("api_key")

    # Validate configuration for non-platform providers
    if provider == "openai":
        if not api_key:
            raise RuntimeError(
                "OpenAI Models provider is selected, but no API key is configured. "
                "Please open Settings → AI Prompt Generation and enter your OpenAI key."
            )
        base_url = base_url or "https://api.openai.com/v1"
    elif provider == "custom":
        if not base_url:
            raise RuntimeError(
                "Custom LLM Endpoint provider is selected, but no Base URL is configured. "
                "Please open Settings → AI Prompt Generation and enter the Base URL."
            )
    else:
        # Should not happen (we only call this for openai/custom), but guard anyway.
        logger.warning("Unexpected provider '%s' for local LLM; falling back to platform API.", provider)
        return _generate_prompts_via_api_server(concept, numberOfClips, previous_prompts, previous_summaries, None)

    chat_url = _build_chat_url(base_url)

    # Build system prompt (mirrors api-server logic, including memory context)
    system_prompt = (
        f"You are a creative video prompt generator. Your task is to generate {numberOfClips} distinct but related "
        f"video prompts based on the following concept.\n\n"
        f"Concept: {concept}\n\n"
        "Requirements:\n"
        f"1. Generate exactly {numberOfClips} different prompts\n"
        "2. Each prompt should be distinct but related to the concept\n"
        "3. Create a cohesive narrative flow across the prompts (they should work together as a sequence)\n"
        "4. Each prompt should be detailed and descriptive for video generation\n"
        "5. Return ONLY a JSON array of strings, with no additional text or explanation\n"
        "6. Format: [\"prompt 1\", \"prompt 2\", \"prompt 3\", ...]"
    )

    if previous_summaries:
        system_prompt += (
            "\n\nIMPORTANT - Memory Context:\n"
            "You have been asked to generate prompts for this concept before. Below are summaries of previous "
            "generations that were created for this workflow. You MUST avoid generating prompts that are too "
            "similar to these previous ones. Create NEW and DIFFERENT variations while still staying true to "
            "the concept.\n\n"
            "Previous generation summaries to avoid similarity with:\n"
            + "\n".join(f"- {summary}" for summary in previous_summaries[:5])
            + "\n\nRemember: Generate FRESH, UNIQUE prompts that are different from the previous ones, "
            "but still relate to the concept."
        )
    elif previous_prompts:
        system_prompt += (
            "\n\nIMPORTANT - Memory Context:\n"
            "You have been asked to generate prompts for this concept before. Below are previous prompts that were "
            "generated for this workflow. You MUST avoid generating prompts that are too similar to these previous "
            "ones. Create NEW and DIFFERENT variations while still staying true to the concept.\n\n"
            "Previous prompts to avoid similarity with:\n"
            + "\n".join(f"- {p}" for p in previous_prompts[:20])
            + "\n\nRemember: Generate FRESH, UNIQUE prompts that are different from the previous ones, "
            "but still relate to the concept."
        )

    system_prompt += (
        "\n\nExample format:\n"
        "[\"A serene sunrise over a misty mountain range with birds flying in the distance\", "
        "\"The same mountain range at midday with hikers on a trail\", "
        "\"The mountain range at sunset with a campfire in the foreground\"]\n\n"
        "Generate the prompts now:"
    )

    user_message = f"Generate {numberOfClips} video prompts for: {concept}"

    # Default models if user didn't specify one
    if not model:
        model = "gpt-4o-mini" if provider == "openai" else "llama3.2"

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.8,
        "max_tokens": 1024,
    }

    logger.debug("=" * 80)
    logger.debug("AI AGENT REQUEST - Sending to local LLM provider")
    logger.debug("=" * 80)
    logger.debug("Provider: %s", provider)
    logger.debug("Chat URL: %s", chat_url)
    logger.debug("Model: %s", model)
    logger.debug("Payload (truncated): %s", json.dumps({**payload, "messages": None})[:500])
    logger.debug("=" * 80)

    try:
        resp = requests.post(chat_url, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()

        data = resp.json()
        if not isinstance(data, dict) or "choices" not in data:
            raise RuntimeError(
                "LLM endpoint responded but format was not recognized as OpenAI-compatible (missing 'choices'). "
                f"Raw response: {data}"
            )

        choices = data.get("choices") or []
        if not choices or not isinstance(choices, list):
            raise RuntimeError(f"LLM endpoint returned empty choices list. Raw response: {data}")

        first_choice = choices[0]
        message = first_choice.get("message") if isinstance(first_choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError(f"LLM endpoint returned empty content. Raw response: {data}")

        raw_response = content

        prompts = _parse_prompts_from_response(raw_response, numberOfClips)

        if len(prompts) != numberOfClips:
            if len(prompts) > numberOfClips:
                prompts = prompts[:numberOfClips]
            elif len(prompts) < numberOfClips and prompts:
                while len(prompts) < numberOfClips:
                    prompts.append(prompts[-1])

        if not prompts or len(prompts) != numberOfClips:
            raise RuntimeError(
                f"LLM endpoint did not return the expected number of prompts. "
                f"Expected {numberOfClips}, got {len(prompts)}. Prompts: {prompts}"
            )

        logger.info("Successfully generated %s prompts from local LLM provider '%s'", len(prompts), provider)
        return prompts

    except requests.exceptions.RequestException as e:
        error_msg = (
            f"Failed to reach LLM endpoint at {chat_url}: {e}. "
            "Please verify your LLM configuration in Settings → AI Prompt Generation."
        )
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e
    except ValueError as e:
        logger.error("LLM endpoint returned invalid JSON: %s", e)
        raise RuntimeError("LLM endpoint returned invalid JSON.") from e


def generate_prompt_summary_via_local_llm(
    prompts: List[str],
    concept: str,
    llm_config: Dict[str, Any],
) -> Optional[str]:
    """
    Generate a short summary of prompts using the configured local LLM (openai/custom).
    Used when llmProvider is not 'platform' so we do not call api-server for summarization.
    Returns None on error (caller can continue without summary).
    """
    provider = llm_config.get("provider") or "platform"
    base_url = llm_config.get("base_url")
    model = llm_config.get("model")
    api_key = llm_config.get("api_key")

    if provider == "openai":
        if not api_key:
            logger.warning("OpenAI provider selected but no API key; skipping local prompt summary")
            return None
        base_url = base_url or "https://api.openai.com/v1"
    elif provider == "custom":
        if not base_url:
            logger.warning("Custom provider selected but no Base URL; skipping local prompt summary")
            return None
    else:
        return None

    chat_url = _build_chat_url(base_url)
    if not model:
        model = "gpt-4o-mini" if provider == "openai" else "llama3.2"

    system_prompt = """You are a prompt summarizer. Your task is to create a concise summary of video generation prompts, focusing on the key themes, subjects, and visual styles that should be avoided in future generations.

Generate a 2-3 sentence summary that captures:
1. The main themes and subjects
2. The visual styles and cinematography approaches
3. Any distinctive elements that should be avoided in future prompts

Be concise and specific."""

    prompts_text = "\n\n".join([f"Prompt {i+1}: {p}" for i, p in enumerate(prompts)])
    user_message = f"Concept: {concept}\n\nPrompts to summarize:\n{prompts_text}\n\nGenerate a concise summary:"

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.3,
        "max_tokens": 256,
    }

    try:
        resp = requests.post(chat_url, json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict) or "choices" not in data:
            logger.warning("Local LLM summary response missing 'choices': %s", data)
            return None
        choices = data.get("choices") or []
        if not choices or not isinstance(choices, list):
            return None
        first_choice = choices[0]
        message = first_choice.get("message") if isinstance(first_choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str) and content.strip():
            logger.debug("Generated prompt summary via local LLM provider '%s'", provider)
            return content.strip()
    except Exception as e:
        logger.warning("Failed to generate prompt summary via local LLM: %s", e)
    return None


def generate_prompts(
    concept: str,
    numberOfClips: int,
    previous_prompts: Optional[List[str]] = None,
    previous_summaries: Optional[List[str]] = None,
    user_id: Optional[str] = None,
) -> List[str]:
    """
    Generate prompts for each clip based on the concept and number of clips.

    Behavior:
    - If preferences.llmProvider is "platform" (default): delegate to api-server
      `/api/generate-prompts` (Platform AI, with subscription limits etc.).
    - If preferences.llmProvider is "openai" or "custom": call the configured
      OpenAI/OpenAI-compatible endpoint directly from the workflow-server,
      completely bypassing the api-server.
    """
    if numberOfClips < 1:
        raise ValueError("numberOfClips must be at least 1")

    if not concept or not concept.strip():
        raise ValueError("concept cannot be empty")

    llm_config = _get_llm_config_from_preferences()
    provider = llm_config.get("provider") or "platform"

    if provider == "platform":
        return _generate_prompts_via_api_server(
            concept,
            numberOfClips,
            previous_prompts=previous_prompts,
            previous_summaries=previous_summaries,
            user_id=user_id,
        )

    if provider in ("openai", "custom"):
        return _generate_prompts_via_local_llm(
            concept,
            numberOfClips,
            previous_prompts=previous_prompts,
            previous_summaries=previous_summaries,
            llm_config=llm_config,
        )

    logger.warning(
        "Unknown llmProvider '%s' in preferences; falling back to Platform AI via api-server.", provider
    )
    return _generate_prompts_via_api_server(
        concept,
        numberOfClips,
        previous_prompts=previous_prompts,
        previous_summaries=previous_summaries,
        user_id=user_id,
    )
