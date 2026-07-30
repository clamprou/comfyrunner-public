"""
API routes for the workflow server.
"""

from fastapi import APIRouter

from routes.preferences import router as preferences_router
from routes.comfyui import router as comfyui_router
from routes.generation import router as generation_router
from routes.stored_workflows import router as stored_workflows_router
from routes.workflows import router as workflows_router
from routes.llm import router as llm_router


def register_routes(app):
    """Register all route modules with the FastAPI app."""
    app.include_router(preferences_router)
    app.include_router(comfyui_router)
    app.include_router(generation_router)
    app.include_router(stored_workflows_router)
    app.include_router(workflows_router)
    app.include_router(llm_router)


__all__ = [
    'register_routes',
    'preferences_router',
    'comfyui_router',
    'generation_router',
    'stored_workflows_router',
    'workflows_router',
    'llm_router',
]
