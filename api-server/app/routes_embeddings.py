"""Embedding routes (extracted from routes_ai.py)."""

import logging

from fastapi import APIRouter, HTTPException, Request, status

from app.internal_auth import is_internal_request_authorized
from app.llm.factory import get_llm_client
from app.models import EmbeddingRequest, EmbeddingResponse
from app.user_errors import sanitize_error_for_user


# Preserve logger name used by previous monolithic module for consistent log routing.
logger = logging.getLogger("app.routes_ai")

router = APIRouter()


@router.post("/embeddings", response_model=EmbeddingResponse)
async def get_embeddings(request: EmbeddingRequest, http_request: Request):
    """
    Generate embeddings for text using OpenAI embeddings API.

    Internal server-to-server calls only (localhost or shared service token).
    """
    if not is_internal_request_authorized(http_request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized internal request",
        )

    if not request.text or not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="text field is required and cannot be empty",
        )

    try:
        llm_client = get_llm_client()

        # Check if client has get_embedding method
        if not hasattr(llm_client, "get_embedding"):
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Embedding generation not supported by current LLM client",
            )

        embedding = await llm_client.get_embedding(request.text)

        return EmbeddingResponse(embedding=embedding)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=sanitize_error_for_user(e, log_context="get_embeddings"),
        )

