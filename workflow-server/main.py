"""
Workflow Server - Main Application
===================================
FastAPI server for managing AI workflows with ComfyUI integration.

This is the main entry point for the workflow server.
All business logic has been extracted to separate modules:
- config/ - Configuration and settings
- utils/ - Utility functions
- services/ - Business logic services
- routes/ - API route handlers
"""

# ==============================================================================
# IMPORTS
# ==============================================================================

import os
import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Config imports
from config.settings import USE_SQLITE_STORAGE
from config.scheduler_config import setup_scheduler

# Routes imports
from routes import register_routes

# Local imports
from workflow_scheduler import get_scheduler
from workflow_executor import execute_workflow


# ==============================================================================
# LOGGING SETUP
# ==============================================================================

class SuppressStatusLogFilter(logging.Filter):
    """Custom filter to suppress access logs for frequently polled endpoints."""
    def filter(self, record):
        message = str(record.getMessage())
        return (
            "/workflows/status" not in message 
            and "/workflows/sync" not in message
            and "/status/" not in message
        )


# Apply the filter to uvicorn access logger
uvicorn_access_logger = logging.getLogger("uvicorn.access")
uvicorn_access_logger.addFilter(SuppressStatusLogFilter())

# Suppress urllib3 DEBUG logs
logging.getLogger("urllib3.connectionpool").setLevel(logging.WARNING)

# Configure logging level
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logging.getLogger("ai_agent").setLevel(logging.DEBUG)
logging.getLogger("workflow_executor").setLevel(logging.DEBUG)
logging.getLogger("workflow_scheduler").setLevel(logging.DEBUG)

logger = logging.getLogger(__name__)


# ==============================================================================
# APPLICATION LIFESPAN
# ==============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize and cleanup workflow scheduler.
    Lifespan event handler for FastAPI.
    """
    try:
        if USE_SQLITE_STORAGE:
            from db import ensure_db_initialized
            from db.migrate_json_to_sqlite import migrate
            from db.repositories.workflow_sync_repo import get_all_workflow_sync_db
            from services.workflow_cache_service import set_workflows_cache
            ensure_db_initialized()
            result = migrate()
            if result.get("errors"):
                for e in result["errors"]:
                    logger.warning("Migration: %s", e)
            from services.preferences_service import ensure_default_preferences
            ensure_default_preferences()
            logger.info(
                "SQLite storage ready (users=%s, workflows=%s, states=%s, prefs=%s, history=%s, prompt_history=%s)",
                result.get("users", 0), result.get("workflows", 0), result.get("states", 0),
                result.get("preferences", False), result.get("history", 0), result.get("prompt_history", 0),
            )
            for uid, list_ in get_all_workflow_sync_db().items():
                set_workflows_cache(uid, list_)
            logger.info("Workflow cache hydrated from DB")
        else:
            from services.preferences_service import ensure_default_preferences
            ensure_default_preferences()
        # Initialize and start scheduler
        scheduler = setup_scheduler(execute_workflow)
        scheduler.start()
        logger.info("Scheduler started successfully")
        
        yield
        
        # Shutdown
        logger.info("Shutting down scheduler")
        scheduler = get_scheduler()
        if scheduler:
            scheduler.stop()
        else:
            logger.warning("Scheduler instance not found during shutdown")
            
    except Exception as e:
        logger.error(f"Lifespan error: {e}")
        traceback.print_exc()
        raise


# ==============================================================================
# FASTAPI APPLICATION
# ==============================================================================

app = FastAPI(lifespan=lifespan)

# CORS configuration
_cors_allow_origins = [
    o.strip()
    for o in os.getenv(
        "WORKFLOW_CORS_ALLOW_ORIGINS", 
        "http://localhost:5173,http://127.0.0.1:5173,null"
    ).split(",")
    if o and o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routes
register_routes(app)


# ==============================================================================
# ENTRYPOINT
# ==============================================================================

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8000)
