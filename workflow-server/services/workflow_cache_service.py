"""
Workflow cache service - manages in-memory workflow cache.
"""

from typing import Dict, List


# In-memory storage for workflows (synced from frontend) - User-scoped
_workflows_cache: Dict[str, List] = {}


def set_workflows_cache(user_id: str, workflows: list) -> None:
    """Update the workflows cache for a specific user."""
    global _workflows_cache
    _workflows_cache[user_id] = workflows


def get_workflows_cache(user_id: str) -> list:
    """Get the workflows cache for a specific user."""
    if user_id not in _workflows_cache:
        _workflows_cache[user_id] = []
    return _workflows_cache[user_id]


def get_workflows_cache_all() -> Dict[str, List]:
    """Get the entire workflows cache (all users)."""
    return _workflows_cache
