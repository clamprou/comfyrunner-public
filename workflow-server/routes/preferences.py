"""
Preferences API routes.
"""

from fastapi import APIRouter

from services.preferences_service import get_preferences, set_preferences
from services.history_service import get_history


router = APIRouter()


@router.get('/preferences')
def get_preferences_route():
    """Get user preferences."""
    return get_preferences()


@router.post('/preferences')
def set_preferences_route(preferences: dict):
    """Save user preferences."""
    set_preferences(preferences)
    return {"ok": True}


@router.get('/history')
def get_history_route():
    """Get generation history."""
    return get_history()
