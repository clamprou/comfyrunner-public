"""OAuth routes (Google) extracted from routes_auth.

PHASE 2 MECHANICAL SPLIT:
- No route path / request / response / dependency / side-effect changes.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status

from app.auth import get_current_user
from app import oauth_service
from app.rate_limit import get_rate_limiter
from app.config import settings


router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google/debug")
async def google_oauth_debug():
    """
    Debug endpoint to check OAuth redirect URI configuration.
    Returns the redirect URI that will be used for Google OAuth.
    """
    return await oauth_service.google_oauth_debug()


@router.get("/debug/runtime")
async def auth_runtime_debug(current_user: dict = Depends(get_current_user)):
    """Debug endpoint to confirm whether shared runtime backends are active."""
    if not settings.enable_debug_endpoints:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    oauth_runtime = await oauth_service.oauth_runtime_debug()
    rate_limiter = get_rate_limiter()
    return {
        **oauth_runtime,
        "rate_limiter": {
            "backend": rate_limiter.backend_name(),
            "redis_enabled": rate_limiter.is_redis_enabled(),
        },
        "user_id": current_user["id"],
    }


@router.get("/google/login")
async def google_login(
    redirect_uri: Optional[str] = Query(None, description="Redirect URI after OAuth (for web app)"),
    client_type: Optional[str] = Query(None, description="Client type: 'web' or 'desktop'"),
):
    """
    Initiate Google OAuth flow.

    Returns the Google OAuth authorization URL for the client to open in external browser.

    Args:
        redirect_uri: Optional redirect URI for web app. If provided, OAuth callback will redirect here instead of Electron protocol.
        client_type: Client type ('web' or 'desktop'). Used to determine redirect destination.
                    If not provided, defaults based on redirect_uri presence (web if redirect_uri provided, desktop otherwise).
    """
    return await oauth_service.google_login(redirect_uri=redirect_uri, client_type=client_type)


@router.get("/google/reauth")
async def google_reauth(
    current_user: dict = Depends(get_current_user),
    redirect_uri: Optional[str] = Query(None, description="Redirect URI after OAuth (for web app)"),
):
    """
    Initiate Google OAuth re-authentication flow for account deletion.

    Uses prompt=login to force re-authentication.
    Returns the Google OAuth authorization URL for the client to open in external browser.
    """
    return await oauth_service.google_reauth(current_user=current_user, redirect_uri=redirect_uri)


@router.get("/google/status/{state}")
async def google_oauth_status(state: str):
    """
    Check Google OAuth status by polling state token.

    Returns status: "pending", "success", "reauth_success", or "error"
    """
    return await oauth_service.google_oauth_status(state)


@router.get("/google/callback")
async def google_callback(
    code: str = Query(..., description="Authorization code from Google"),
    state: str = Query(..., description="State token for CSRF protection"),
    error: str = Query(None, description="Error from Google OAuth"),
):
    """
    Handle Google OAuth callback.

    Exchanges authorization code for user info, creates/updates user,
    and redirects to frontend with JWT token.
    """
    return await oauth_service.google_callback(code=code, state=state, error=error)


@router.get("/youtube/connect")
async def youtube_connect(current_user: dict = Depends(get_current_user)):
    """Initiate YouTube OAuth connection flow for the authenticated user."""
    return await oauth_service.youtube_connect(current_user=current_user)


@router.get("/youtube/status/{state}")
async def youtube_oauth_status(state: str):
    """Check YouTube OAuth status by state token."""
    return await oauth_service.youtube_oauth_status(state)


@router.get("/youtube/callback")
async def youtube_callback(
    code: str = Query(..., description="Authorization code from Google/YouTube"),
    state: str = Query(..., description="State token for CSRF protection"),
    error: str = Query(None, description="Error from OAuth provider"),
):
    """Handle YouTube OAuth callback."""
    return await oauth_service.youtube_callback(code=code, state=state, error=error)

