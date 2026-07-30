"""Prompt-generation routes (extracted from routes_ai.py)."""

import json
import logging
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, status

from app.auth import decode_access_token
from app.config import settings
from app.internal_auth import is_internal_request_authorized
from app.llm.factory import get_llm_client
from app.user_errors import sanitize_error_for_user
from app.models import (
    ChatMessage,
    PromptGenerationRequest,
    PromptGenerationResponse,
    SummarizePromptsRequest,
    SummarizePromptsResponse,
)
from app.repositories.usage_repository import try_execute_and_increment


# Preserve logger name used by previous monolithic module for consistent log routing.
logger = logging.getLogger("app.routes_ai")

router = APIRouter()


@router.post("/generate-prompts", response_model=PromptGenerationResponse)
async def generate_prompts(
    request: PromptGenerationRequest,
    http_request: Request,
    authorization: Optional[str] = None,
):
    """
    Generate diverse prompts for video clips based on a concept.
    
    Requires authentication via JWT token and valid subscription, OR
    X-User-Id with internal service authorization (localhost or shared token).
    It generates distinct but related prompts for each clip
    to create a cohesive multi-clip video.
    
    IMPORTANT: Limits are enforced per user_id, not per token.
    - user_id is extracted from JWT "sub" claim
    - Multiple clients (web/desktop) for same user share limits
    """
    from app.subscription import can_user_execute_workflow

    # Check if this is an internal call (X-User-Id header)
    user_id = http_request.headers.get("X-User-Id")

    if user_id:
        if not is_internal_request_authorized(http_request):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized internal request",
            )
    else:
        # Regular authenticated call - extract user_id from JWT "sub" claim
        auth_header = http_request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

        token = auth_header.split(" ")[1]
        payload = decode_access_token(token)
        if not payload:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    # Platform-provided LLM → enforce subscription + usage limits
    can_execute, message = can_user_execute_workflow(user_id)
    if not can_execute:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)

    success, message = try_execute_and_increment(user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)

    if request.number_of_clips < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="number_of_clips must be at least 1",
        )

    if not request.concept or not request.concept.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="concept cannot be empty")

    # Create system prompt for prompt generation using platform AI
    system_prompt = f"""You are a creative video prompt generator. Your task is to generate {request.number_of_clips} distinct but related video prompts based on the following concept.

Concept: {request.concept}

Requirements:
1. Generate exactly {request.number_of_clips} different prompts
2. Each prompt should be distinct but related to the concept
3. Create a cohesive narrative flow across the prompts (they should work together as a sequence)
4. Each prompt should be detailed and descriptive for video generation
5. Return ONLY a JSON array of strings, with no additional text or explanation
6. Format: ["prompt 1", "prompt 2", "prompt 3", ...]"""

    # Add memory instructions if previous summaries or prompts are provided
    if request.previous_summaries and len(request.previous_summaries) > 0:
        system_prompt += f"""

IMPORTANT - Memory Context:
You have been asked to generate prompts for this concept before. Below are summaries of previous generations that were created for this workflow. You MUST avoid generating prompts that are too similar to these previous ones. Create NEW and DIFFERENT variations while still staying true to the concept.

Previous generation summaries to avoid similarity with:
{chr(10).join([f"- {summary}" for summary in request.previous_summaries[:5]])}

Remember: Generate FRESH, UNIQUE prompts that are different from the previous ones, but still relate to the concept."""
    elif request.previous_prompts and len(request.previous_prompts) > 0:
        system_prompt += f"""

IMPORTANT - Memory Context:
You have been asked to generate prompts for this concept before. Below are previous prompts that were generated for this workflow. You MUST avoid generating prompts that are too similar to these previous ones. Create NEW and DIFFERENT variations while still staying true to the concept.

Previous prompts to avoid similarity with:
{chr(10).join([f"- {prompt}" for prompt in request.previous_prompts[:20]])}

Remember: Generate FRESH, UNIQUE prompts that are different from the previous ones, but still relate to the concept."""

    system_prompt += """

Example format:
["A serene sunrise over...", "A mountain range at...", "A mountain range at sunset with a campfire in the foreground..."]

Generate the prompts now:"""

    user_message = f"Generate {request.number_of_clips} video prompts for: {request.concept}"

    # Always use the platform LLM client for backend prompt generation
    llm_client = get_llm_client()

    try:
        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_message),
        ]

        logger.debug("\n" + "╔" + "═" * 78 + "╗")
        logger.debug("║" + " " * 20 + "🚀 OPENAI API REQUEST" + " " * 38 + "║")
        logger.debug("╠" + "═" * 78 + "╣")
        logger.debug("║ " + f"📋 Request Details:".ljust(77) + "║")
        logger.debug("║ " + f"   • Concept: {request.concept}".ljust(77) + "║")
        logger.debug("║ " + f"   • Number of Clips: {request.number_of_clips}".ljust(77) + "║")
        if request.previous_summaries and len(request.previous_summaries) > 0:
            logger.debug(
                "║ "
                + f"   • Previous Summaries: {len(request.previous_summaries)} summaries in memory".ljust(77)
                + "║"
            )
        elif request.previous_prompts and len(request.previous_prompts) > 0:
            logger.debug(
                "║ "
                + f"   • Previous Prompts: {len(request.previous_prompts)} prompts in memory".ljust(77)
                + "║"
            )
        logger.debug("╠" + "─" * 78 + "╣")
        logger.debug("║ " + f"⚙️  API Configuration:".ljust(77) + "║")
        logger.debug("║ " + f"   • Model: {settings.openai_model}".ljust(77) + "║")
        logger.debug("║ " + f"   • Temperature: {settings.openai_temperature}".ljust(77) + "║")
        logger.debug("║ " + f"   • Stream: False".ljust(77) + "║")
        logger.debug("╠" + "─" * 78 + "╣")
        logger.debug("║ " + f"💬 Messages Being Sent:".ljust(77) + "║")

        for i, msg in enumerate(messages, 1):
            role_icon = "🤖" if msg.role == "system" else "👤"
            logger.debug("║ " + f"   {role_icon} Message {i} ({msg.role.upper()}):".ljust(77) + "║")
            logger.debug("║ " + f"      ┌─ Content ({len(msg.content)} chars)".ljust(77) + "║")

            content_lines = msg.content.split("\n")
            for line in content_lines:
                if len(line) > 70:
                    logger.debug("║ " + f"      │ {line[:67]}...".ljust(77) + "║")
                else:
                    logger.debug("║ " + f"      │ {line}".ljust(77) + "║")
            logger.debug("║ " + f"      └─".ljust(77) + "║")
            if i < len(messages):
                logger.debug("║ " + "".ljust(77) + "║")

        logger.debug("╚" + "═" * 78 + "╝\n")

        response_content_raw = await llm_client.chat(
            messages=messages,
            model=settings.openai_model,
            temperature=settings.openai_temperature,
            stream=False,
        )

        response_content = response_content_raw if isinstance(response_content_raw, str) else ""

        logger.debug("\n" + "╔" + "═" * 78 + "╗")
        logger.debug("║" + " " * 18 + "✅ OPENAI API RESPONSE" + " " * 38 + "║")
        logger.debug("╠" + "═" * 78 + "╣")
        logger.debug("║ " + f"📊 Response Summary:".ljust(77) + "║")
        logger.debug("║ " + f"   • Length: {len(response_content)} characters".ljust(77) + "║")
        logger.debug("║ " + f"   • Lines: {len(response_content.split(chr(10)))}".ljust(77) + "║")
        logger.debug("╠" + "─" * 78 + "╣")
        logger.debug("║ " + f"📝 Response Content:".ljust(77) + "║")
        logger.debug("║ " + f"   ┌─".ljust(77) + "║")

        content_lines = response_content.split("\n")
        max_lines_to_show = 50

        for i, line in enumerate(content_lines[:max_lines_to_show]):
            if len(line) > 70:
                logger.debug("║ " + f"   │ {line[:67]}...".ljust(77) + "║")
            else:
                logger.debug("║ " + f"   │ {line}".ljust(77) + "║")

        if len(content_lines) > max_lines_to_show:
            remaining = len(content_lines) - max_lines_to_show
            logger.debug("║ " + f"   │ ... ({remaining} more lines) ...".ljust(77) + "║")

        logger.debug("║ " + f"   └─".ljust(77) + "║")
        logger.debug("╚" + "═" * 78 + "╝\n")

        prompts = _parse_prompts_from_response(response_content, request.number_of_clips)

        if len(prompts) != request.number_of_clips:
            if len(prompts) > request.number_of_clips:
                prompts = prompts[: request.number_of_clips]
            elif len(prompts) < request.number_of_clips:
                while len(prompts) < request.number_of_clips:
                    prompts.append(prompts[-1] if prompts else request.concept)

        return PromptGenerationResponse(prompts=prompts)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=sanitize_error_for_user(e, log_context="generate_prompts"),
        )


def _parse_prompts_from_response(response: str, expected_count: int) -> list:
    """
    Parse prompts from LLM response.
    Handles various formats: JSON array, numbered list, bullet points, etc.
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


@router.post("/summarize-prompts", response_model=SummarizePromptsResponse)
async def summarize_prompts(request: SummarizePromptsRequest, http_request: Request):
    """
    Generate a summary of video generation prompts using platform AI.

    Internal server-to-server calls only (localhost or shared service token).
    """
    if not is_internal_request_authorized(http_request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized internal request",
        )

    if not request.prompts or len(request.prompts) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompts field is required and cannot be empty",
        )

    if not request.concept or not request.concept.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="concept field is required and cannot be empty",
        )

    try:
        system_prompt = """You are a prompt summarizer. Your task is to create a concise summary of video generation prompts, focusing on the key themes, subjects, and visual styles that should be avoided in future generations.

Generate a 2-3 sentence summary that captures:
1. The main themes and subjects
2. The visual styles and cinematography approaches
3. Any distinctive elements that should be avoided in future prompts

Be concise and specific."""

        prompts_text = "\n\n".join([f"Prompt {i+1}: {prompt}" for i, prompt in enumerate(request.prompts)])
        user_message = (
            f"Concept: {request.concept}\n\nPrompts to summarize:\n{prompts_text}\n\nGenerate a concise summary:"
        )

        # Always use platform LLM for summarization (BYOK is handled by workflow-server locally)
        llm_client = get_llm_client()
        model = settings.openai_model
        temperature = settings.openai_temperature

        messages = [ChatMessage(role="system", content=system_prompt), ChatMessage(role="user", content=user_message)]

        summary_response = await llm_client.chat(
            messages=messages,
            model=model,
            temperature=temperature,
            stream=False,
        )

        summary = summary_response if isinstance(summary_response, str) else ""

        return SummarizePromptsResponse(summary=summary.strip())

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=sanitize_error_for_user(e, log_context="summarize_prompts"),
        )

