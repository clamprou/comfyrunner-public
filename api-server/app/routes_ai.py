"""AI routes (aggregator).

This file keeps the original router (`/api`, tag `ai`) and includes smaller
feature-specific routers to improve maintainability.
"""

from fastapi import APIRouter

from app.routes_chat import router as chat_router
from app.routes_prompts import router as prompts_router
from app.routes_embeddings import router as embeddings_router

router = APIRouter(prefix="/api", tags=["ai"])

router.include_router(chat_router)
router.include_router(prompts_router)
router.include_router(embeddings_router)

