"""OAuth service layer extracted from routes.

PHASE 1 REFACTOR NOTE:
- This module intentionally preserves behavior (including edge cases) from
  `app/routes_auth.py`.
- Route paths, responses, error codes, and side effects must remain unchanged.
"""

import uuid
import json
import secrets
import html
import logging
from typing import Any, Optional, Tuple
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import HTTPException, status
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from urllib.parse import urlencode, urlparse

from app.config import settings
from app.auth import create_access_token, get_current_user
from app.repositories.user_repository import (
    get_user_by_email,
    create_user,
    update_user_email_verified,
    update_user_verification_token,
    get_user_by_id,
    set_user_reauthenticated,
    is_user_reauthenticated,
    has_auth_provider,
    add_user_auth_provider,
)
from app.repositories.youtube_repository import (
    get_user_youtube_credential,
    upsert_user_youtube_credential,
    delete_user_youtube_credential,
    update_access_token,
    is_token_expired,
)
from app.deleted_account_cooldown import is_email_on_cooldown


OAUTH_STATE_TTL_SECONDS = 60 * 10


class OAuthStateStore:
    """Redis-backed OAuth state store with in-memory fallback."""

    def __init__(self, redis_url: Optional[str], ttl_seconds: int):
        self._memory_store = {}
        self._ttl_seconds = ttl_seconds
        self._logger = logging.getLogger(__name__)
        self._redis = None
        self._redis_url = redis_url
        if redis_url:
            try:
                import redis

                # Railway/proxied Redis connections can drop idle sockets; these settings
                # make redis-py proactively validate sockets and keep them alive.
                self._redis = redis.from_url(
                    redis_url,
                    decode_responses=True,
                    socket_keepalive=True,
                    health_check_interval=30,
                    retry_on_timeout=True,
                )
                # Fail fast if URL is invalid/unreachable at startup.
                self._redis.ping()
            except Exception as exc:
                self._logger.warning(
                    "Redis OAuth state store unavailable, falling back to memory store: %s",
                    exc,
                )
                self._redis = None

    def _key(self, state: str) -> str:
        return f"oauth:state:{state}"

    def _serialize(self, value: Any) -> str:
        if isinstance(value, dict):
            payload = dict(value)
            timestamp = payload.get("timestamp")
            if isinstance(timestamp, datetime):
                payload["timestamp"] = timestamp.isoformat()
            return json.dumps(payload)
        return json.dumps(value)

    def _deserialize(self, raw_value: Optional[str]) -> Any:
        if raw_value is None:
            return None
        value = json.loads(raw_value)
        if isinstance(value, dict) and isinstance(value.get("timestamp"), str):
            try:
                value["timestamp"] = datetime.fromisoformat(value["timestamp"])
            except ValueError:
                value["timestamp"] = datetime.utcnow()
        return value

    def __setitem__(self, state: str, value: Any) -> None:
        if self._redis:
            try:
                self._redis.setex(self._key(state), self._ttl_seconds, self._serialize(value))
                return
            except Exception as exc:
                # If Redis drops (e.g. broken pipe), don't 500 the OAuth login flow.
                self._logger.warning("Redis write failed, falling back to memory store: %s", exc)
                self._redis = None
        self._memory_store[state] = value

    def __contains__(self, state: str) -> bool:
        return self.get(state) is not None

    def __delitem__(self, state: str) -> None:
        if self._redis:
            try:
                self._redis.delete(self._key(state))
                return
            except Exception as exc:
                self._logger.warning("Redis delete failed, falling back to memory store: %s", exc)
                self._redis = None
        self._memory_store.pop(state, None)

    def get(self, state: str) -> Any:
        if self._redis:
            try:
                return self._deserialize(self._redis.get(self._key(state)))
            except Exception as exc:
                self._logger.warning("Redis read failed, falling back to memory store: %s", exc)
                self._redis = None
        return self._memory_store.get(state)

    def items(self):
        if self._redis:
            # Cleanup loops are only needed for in-memory mode; Redis relies on TTL.
            return []
        return self._memory_store.items()

    def backend_name(self) -> str:
        return "redis" if self._redis else "memory"

    def is_redis_enabled(self) -> bool:
        return self._redis is not None


# OAuth state store (Redis in production; memory fallback in local/dev)
_oauth_states = OAuthStateStore(settings.redis_url, OAUTH_STATE_TTL_SECONDS)

# Google OAuth endpoints
GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_ENDPOINT = "https://www.googleapis.com/oauth2/v2/userinfo"
YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
YOUTUBE_READ_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
YOUTUBE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
YOUTUBE_CHANNELS_ENDPOINT = "https://www.googleapis.com/youtube/v3/channels"
YOUTUBE_UPLOAD_ENDPOINT = "https://www.googleapis.com/upload/youtube/v3/videos"


def _validate_web_redirect_uri(redirect_uri: Optional[str]) -> Optional[str]:
    """Validate web redirect URI against configured origin allowlist."""
    if not redirect_uri:
        return None

    parsed = urlparse(redirect_uri)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid redirect_uri format",
        )

    allowed_origins = []
    if settings.allowed_oauth_redirect_origins:
        allowed_origins = [
            origin.strip().rstrip("/")
            for origin in settings.allowed_oauth_redirect_origins.split(",")
            if origin.strip()
        ]
    elif settings.web_app_url:
        allowed_origins = [settings.web_app_url.rstrip("/")]

    origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    if allowed_origins and origin not in allowed_origins:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="redirect_uri origin is not allowed",
        )

    return redirect_uri


def _create_or_get_google_user(email: str) -> dict:
    """
    Create a new user from Google OAuth or return existing user.

    Args:
        email: User's email from Google profile

    Returns:
        User dictionary

    Raises:
        Exception: If database connection fails or other database error occurs
    """
    import logging

    logger = logging.getLogger(__name__)

    try:
        # Check deletion cooldown (same email cannot re-register for N days)
        cooldown_ends_at = is_email_on_cooldown(email)
        if cooldown_ends_at is not None:
            ends_str = cooldown_ends_at.strftime("%Y-%m-%d")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You recently deleted an account linked to this email. You cannot re-register until {ends_str}. If you believe this is an error, contact support.",
            )

        # Check if user already exists
        existing_user = get_user_by_email(email)

        if existing_user:
            # User exists - ensure Google provider is linked
            if not has_auth_provider(existing_user["id"], "google"):
                add_user_auth_provider(existing_user["id"], "google")

            # If email is not verified, verify it now (Google verifies emails)
            if not existing_user.get("email_verified", False):
                update_user_email_verified(existing_user["id"], True)
                # Clear verification token if it exists
                update_user_verification_token(existing_user["id"], None, None)
                # Refresh user data
                existing_user = get_user_by_email(email)
            return existing_user

        # Create new user (OAuth users have no password and email is verified)
        # For OAuth users, terms and privacy are accepted implicitly when they click "Continue with Google"
        # This represents acceptance via the disclosure text shown before the OAuth button on the signup page
        # which states "By continuing, you agree to our Terms of Service and Privacy Policy"
        user_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        create_user(
            user_id=user_id,
            email=email,
            hashed_password=None,  # OAuth users don't have passwords
            email_verified=True,  # Google verifies emails
            email_verification_token=None,
            email_verification_token_expires=None,
            terms_accepted_at=now,
            privacy_accepted_at=now,
            auth_provider="google",  # Add Google auth provider
        )

        # Return the newly created user
        return get_user_by_email(email)
    except HTTPException:
        # Cooldown or other HTTP error: re-raise so callback can use detail in redirect
        raise
    except Exception as e:
        logger.error(f"Database error in _create_or_get_google_user: {e}")
        raise


async def google_oauth_debug():
    """
    Debug endpoint to check OAuth redirect URI configuration.
    Returns the redirect URI that will be used for Google OAuth.
    """
    base_url = settings.backend_base_url.rstrip("/")
    redirect_uri = f"{base_url}/auth/google/callback"
    return {
        "backend_base_url": settings.backend_base_url,
        "redirect_uri": redirect_uri,
        "message": "Add this exact redirect_uri to Google OAuth Console",
    }


async def oauth_runtime_debug():
    """Return runtime info for OAuth-related shared state."""
    return {
        "oauth_state_store": {
            "backend": _oauth_states.backend_name(),
            "redis_enabled": _oauth_states.is_redis_enabled(),
            "ttl_seconds": OAUTH_STATE_TTL_SECONDS,
        }
    }


async def google_login(
    redirect_uri: Optional[str] = None,
    client_type: Optional[str] = None,
):
    """
    Initiate Google OAuth flow.

    Returns the Google OAuth authorization URL for the client to open in external browser.

    Args:
        redirect_uri: Optional redirect URI for web app. If provided, OAuth callback will redirect here instead of Electron protocol.
        client_type: Client type ('web' or 'desktop'). Used to determine redirect destination.
                    If not provided, defaults based on redirect_uri presence (web if redirect_uri provided, desktop otherwise).
    """
    import logging

    logger = logging.getLogger(__name__)
    redirect_uri = _validate_web_redirect_uri(redirect_uri)

    # Determine client type if not provided
    if not client_type:
        client_type = "web" if redirect_uri else "desktop"

    # Validate client_type
    if client_type not in ("web", "desktop"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="client_type must be 'web' or 'desktop'"
        )

    # Generate state token for CSRF protection
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = {
        "timestamp": datetime.utcnow(),
        "token": None,
        "error": None,
        "redirect_uri": redirect_uri,  # Store redirect URI for web app
        "client_type": client_type,  # Store client type to determine redirect destination
    }

    # Clean up old states (older than 10 minutes)
    cutoff_time = datetime.utcnow() - timedelta(minutes=10)
    expired_states = [
        s
        for s, data in _oauth_states.items()
        if (isinstance(data, dict) and data.get("timestamp", datetime.utcnow()) < cutoff_time)
        or (not isinstance(data, dict) and isinstance(data, datetime) and data < cutoff_time)
    ]  # Backward compatibility with type check
    for expired_state in expired_states:
        del _oauth_states[expired_state]

    # Use backend_base_url for redirect URI (Google requires HTTP/HTTPS, not custom protocols)
    # We'll redirect to custom protocol after processing the callback
    # For Railway: backend_base_url should be set to the Railway URL
    # For local: backend_base_url should be http://localhost:8001
    # Remove trailing slash if present to avoid double slashes
    base_url = settings.backend_base_url.rstrip("/")
    # Note: redirect_uri parameter is for web app callback, not Google OAuth redirect
    # Google OAuth redirect URI is always the backend callback endpoint
    google_redirect_uri = f"{base_url}/auth/google/callback"

    # Log the redirect URI for debugging
    logger.info(f"Google OAuth redirect_uri: {google_redirect_uri}")

    # Build authorization URL
    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "select_account",  # Force account selection
    }

    auth_url = f"{GOOGLE_AUTHORIZATION_ENDPOINT}?{urlencode(params)}"

    # Return JSON with auth URL and state token for polling
    # Client will open this URL in external browser using shell.openExternal()
    # and poll /auth/google/status/{state} to check completion
    return JSONResponse(content={"auth_url": auth_url, "state": state})


async def google_reauth(
    current_user: dict,
    redirect_uri: Optional[str] = None,
):
    """
    Initiate Google OAuth re-authentication flow for account deletion.

    Uses prompt=login to force re-authentication.
    Returns the Google OAuth authorization URL for the client to open in external browser.
    """
    import logging

    logger = logging.getLogger(__name__)
    redirect_uri = _validate_web_redirect_uri(redirect_uri)

    user_id = current_user["id"]

    # Check if user is OAuth user (no password)
    user_record = get_user_by_id(user_id)
    if not user_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Check if user has password provider
    if has_auth_provider(user_id, "password"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This endpoint is only for OAuth users. Password users should use password re-authentication.",
        )

    # Check if user has Google provider
    if not has_auth_provider(user_id, "google"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google authentication is not linked to this account.",
        )

    # Generate state token for CSRF protection
    # Store user_id in state for verification
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = {
        "timestamp": datetime.utcnow(),
        "token": None,
        "error": None,
        "redirect_uri": redirect_uri or f"{settings.web_app_url}/profile" if settings.web_app_url else None,
        "client_type": "web",
        "purpose": "reauth",  # Mark this as re-authentication
        "user_id": user_id,  # Store user_id for verification
    }

    # Clean up old states (older than 10 minutes)
    cutoff_time = datetime.utcnow() - timedelta(minutes=10)
    expired_states = [
        s
        for s, data in _oauth_states.items()
        if (isinstance(data, dict) and data.get("timestamp", datetime.utcnow()) < cutoff_time)
        or (not isinstance(data, dict) and isinstance(data, datetime) and data < cutoff_time)
    ]
    for expired_state in expired_states:
        del _oauth_states[expired_state]

    # Use backend_base_url for redirect URI
    base_url = settings.backend_base_url.rstrip("/")
    google_redirect_uri = f"{base_url}/auth/google/callback"

    # Build authorization URL with prompt=login to force re-authentication
    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "login",  # Force re-authentication
    }

    auth_url = f"{GOOGLE_AUTHORIZATION_ENDPOINT}?{urlencode(params)}"

    return JSONResponse(content={"auth_url": auth_url, "state": state})


async def google_oauth_status(state: str):
    """
    Check Google OAuth status by polling state token.

    Returns status: "pending", "success", "reauth_success", or "error"
    """
    # Check if state exists
    if state not in _oauth_states:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="OAuth state not found or expired"
        )

    # Get state data (handle both old and new format)
    state_data = _oauth_states.get(state)
    if isinstance(state_data, dict):
        # New format
        token = state_data.get("token")
        error = state_data.get("error")
        purpose = state_data.get("purpose")

        if token == "reauth_success" or (token and purpose == "reauth"):
            # Re-authentication successful
            return JSONResponse(
                content={"status": "reauth_success", "message": "Re-authentication successful"}
            )
        elif token:
            # Success - return token and mark as consumed (optional: can keep for a bit)
            return JSONResponse(content={"status": "success", "token": token})
        elif error:
            # Error occurred
            return JSONResponse(content={"status": "error", "message": error})
        else:
            # Still pending
            return JSONResponse(content={"status": "pending"})
    else:
        # Old format - just a timestamp, means still pending
        return JSONResponse(content={"status": "pending"})


async def google_callback(
    code: str,
    state: str,
    error: Optional[str] = None,
):
    """
    Handle Google OAuth callback.

    Exchanges authorization code for user info, creates/updates user,
    and redirects to frontend with JWT token.
    """
    def _error_redirect(message: str):
        if state in _oauth_states:
            existing = _oauth_states.get(state)
            if isinstance(existing, dict):
                _oauth_states[state] = {
                    "timestamp": existing.get("timestamp", datetime.utcnow()),
                    "token": None,
                    "error": message,
                }
            else:
                _oauth_states[state] = {
                    "timestamp": existing if isinstance(existing, datetime) else datetime.utcnow(),
                    "token": None,
                    "error": message,
                }
        redirect_params = {"status": "error", "message": message}
        redirect_uri = None
        state_data_local = _oauth_states.get(state)
        if isinstance(state_data_local, dict):
            redirect_uri = state_data_local.get("redirect_uri")
        if redirect_uri:
            return RedirectResponse(url=f"{redirect_uri}?{urlencode(redirect_params)}", status_code=302)
        safe_message = html.escape(message, quote=True)
        electron_url = f"comfyrunner://auth?{urlencode(redirect_params)}"
        return HTMLResponse(
            content=f"<html><body><h3>Sign-In Error</h3><p>{safe_message}</p><script>window.location.href='{electron_url}';</script></body></html>"
        )

    if error:
        return _error_redirect(f"Google OAuth error: {error}")

    if state not in _oauth_states:
        _oauth_states[state] = {
            "timestamp": datetime.utcnow(),
            "token": None,
            "error": "Invalid or expired OAuth state token",
        }
        return _error_redirect("Invalid or expired OAuth state token")

    state_data = _oauth_states.get(state)
    if not isinstance(state_data, dict):
        state_data = {
            "timestamp": datetime.utcnow(),
            "token": None,
            "error": None,
            "client_type": "desktop",
        }
        _oauth_states[state] = state_data

    try:
        base_url = settings.backend_base_url.rstrip("/")
        redirect_uri = f"{base_url}/auth/google/callback"

        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                GOOGLE_TOKEN_ENDPOINT,
                data={
                    "client_id": settings.google_oauth_client_id,
                    "client_secret": settings.google_oauth_client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            if token_response.status_code != 200:
                return _error_redirect(f"Failed to exchange authorization code: {token_response.text}")

            token_data = token_response.json()
            access_token = token_data.get("access_token")
            if not access_token:
                return _error_redirect("No access token received from Google")

            userinfo_response = await client.get(
                GOOGLE_USERINFO_ENDPOINT, headers={"Authorization": f"Bearer {access_token}"}
            )
            if userinfo_response.status_code != 200:
                return _error_redirect("Failed to get user info from Google")
            email = (userinfo_response.json() or {}).get("email")
            if not email:
                return _error_redirect("No email address in Google profile")

        purpose = state_data.get("purpose")
        expected_user_id = state_data.get("user_id")
        if purpose == "reauth" and expected_user_id:
            user_record = get_user_by_email(email)
            if not user_record or user_record["id"] != expected_user_id:
                return _error_redirect("Re-authentication failed: Google account does not match your account")
            set_user_reauthenticated(expected_user_id)
            _oauth_states[state] = {
                "timestamp": state_data.get("timestamp", datetime.utcnow()),
                "token": "reauth_success",
                "error": None,
                "user_id": expected_user_id,
            }
            redirect_target = state_data.get("redirect_uri")
            params = {"status": "reauth_success", "message": "Re-authentication successful"}
            if redirect_target:
                return RedirectResponse(url=f"{redirect_target}?{urlencode(params)}", status_code=302)
            return HTMLResponse("<html><body>Re-authentication successful. You can close this window.</body></html>")

        user = _create_or_get_google_user(email)
        access_token_jwt = create_access_token(data={"sub": user["id"]})
        redirect_target = state_data.get("redirect_uri")
        client_type = state_data.get("client_type", "desktop")
        _oauth_states[state] = {
            "timestamp": state_data.get("timestamp", datetime.utcnow()),
            "token": access_token_jwt,
            "error": None,
            "redirect_uri": redirect_target,
            "client_type": client_type,
        }

        if client_type == "web" and redirect_target:
            return RedirectResponse(url=f"{redirect_target}?status=success&token={access_token_jwt}", status_code=302)

        electron_url = f"comfyrunner://auth?status=success&token={access_token_jwt}"
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Sign-In Successful</title>
    <meta charset="UTF-8">
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue', sans-serif;
            background-color: #030712;
            color: #e5e7eb;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 1rem;
        }}
        .container {{
            width: 100%;
            max-width: 28rem;
            padding: 1.5rem;
            background-color: #111827;
            border: 1px solid #1f2937;
            border-radius: 0.75rem;
        }}
        .header {{
            text-align: center;
            margin-bottom: 1.5rem;
        }}
        .header h1 {{
            font-size: 1.5rem;
            font-weight: 600;
            color: #e5e7eb;
            margin-bottom: 0.5rem;
        }}
        .content {{
            text-align: center;
            padding: 2rem 0;
        }}
        .icon {{
            width: 3rem;
            height: 3rem;
            color: #10b981;
            margin: 0 auto 1rem;
        }}
        .success-title {{
            font-size: 1.125rem;
            font-weight: 600;
            color: #6ee7b7;
            margin-bottom: 0.5rem;
        }}
        .success-message {{
            font-size: 0.875rem;
            color: #9ca3af;
            margin-bottom: 1rem;
        }}
        .redirect-message {{
            font-size: 0.75rem;
            color: #6b7280;
            margin-top: 1rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Google Sign-In</h1>
        </div>
        <div class="content">
            <svg class="icon" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
            <p class="success-title">Sign-In Successful!</p>
            <p class="success-message">You have been successfully signed in with Google.</p>
            <p class="redirect-message">You can now close this window and return to the app.</p>
        </div>
    </div>
    <script>
        setTimeout(() => {{
            window.location.href = '{electron_url}';
        }}, 1000);
    </script>
</body>
</html>
"""
        return HTMLResponse(content=html_content)
    except Exception as e:
        if isinstance(e, HTTPException):
            return _error_redirect(e.detail if isinstance(e.detail, str) else str(e.detail))
        return _error_redirect(f"OAuth callback error: {str(e)}")


def _ensure_youtube_oauth_enabled() -> None:
    if not settings.youtube_oauth_client_id or not settings.youtube_oauth_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="YouTube OAuth is not configured on the server",
        )


def _youtube_redirect_uri() -> str:
    base_url = settings.backend_base_url.rstrip("/")
    return f"{base_url}/auth/youtube/callback"


async def youtube_connect(current_user: dict):
    _ensure_youtube_oauth_enabled()

    user_id = current_user["id"]
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = {
        "timestamp": datetime.utcnow(),
        "token": None,
        "error": None,
        "client_type": "desktop",
        "purpose": "youtube_connect",
        "user_id": user_id,
    }

    scope = settings.youtube_oauth_scopes or f"{YOUTUBE_UPLOAD_SCOPE} {YOUTUBE_READ_SCOPE}"
    params = {
        "client_id": settings.youtube_oauth_client_id,
        "redirect_uri": _youtube_redirect_uri(),
        "response_type": "code",
        "scope": scope,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"{YOUTUBE_AUTHORIZATION_ENDPOINT}?{urlencode(params)}"
    return JSONResponse(content={"auth_url": auth_url, "state": state})


async def youtube_oauth_status(state: str):
    if state not in _oauth_states:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OAuth state not found or expired")
    state_data = _oauth_states.get(state)
    if not isinstance(state_data, dict):
        return JSONResponse(content={"status": "pending"})
    if state_data.get("token") == "youtube_connected":
        return JSONResponse(content={"status": "success"})
    if state_data.get("error"):
        return JSONResponse(content={"status": "error", "message": state_data.get("error")})
    return JSONResponse(content={"status": "pending"})


async def youtube_status(current_user: dict):
    user_id = current_user["id"]
    cred = get_user_youtube_credential(user_id)
    if not cred:
        return JSONResponse(content={"connected": False})
    return JSONResponse(
        content={
            "connected": True,
            "channel_id": cred.get("channel_id"),
            "channel_title": cred.get("channel_title"),
            "expires_at": cred.get("expires_at").isoformat() if cred.get("expires_at") else None,
            "has_refresh_token": bool(cred.get("refresh_token")),
        }
    )


async def youtube_disconnect(current_user: dict):
    user_id = current_user["id"]
    delete_user_youtube_credential(user_id)
    return JSONResponse(content={"success": True})


async def _fetch_youtube_channel(access_token: str) -> tuple[Optional[str], Optional[str]]:
    async with httpx.AsyncClient() as client:
        response = await client.get(
            YOUTUBE_CHANNELS_ENDPOINT,
            params={"part": "snippet", "mine": "true"},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if response.status_code != 200:
            return None, None
        data = response.json()
        items = data.get("items") or []
        if not items:
            return None, None
        first = items[0]
        return first.get("id"), (first.get("snippet") or {}).get("title")


def _expires_at_from_token_response(token_data: dict) -> Optional[datetime]:
    expires_in = token_data.get("expires_in")
    if not expires_in:
        return None
    return datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))


async def youtube_callback(code: str, state: str, error: Optional[str] = None):
    _ensure_youtube_oauth_enabled()
    if state not in _oauth_states:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OAuth state token")
    state_data = _oauth_states.get(state)
    if not isinstance(state_data, dict) or state_data.get("purpose") != "youtube_connect":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state")
    user_id = state_data.get("user_id")
    if error:
        _oauth_states[state] = {**state_data, "error": f"YouTube OAuth error: {error}", "token": None}
        safe_error = html.escape(error, quote=True)
        return HTMLResponse(
            f"""
<!DOCTYPE html>
<html>
<head>
    <title>YouTube Connection Error</title>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; background: #111827; color: #e5e7eb; padding: 1rem; }}
        .container {{ width: 100%; max-width: 28rem; border: 1px solid #1f2937; border-radius: 0.75rem; background: #111827; padding: 1.5rem; text-align: center; }}
        .title {{ color: #f87171; font-weight: 600; font-size: 1.125rem; margin-bottom: 0.5rem; }}
        .text {{ color: #9ca3af; font-size: 0.875rem; }}
    </style>
</head>
<body>
    <div class="container">
        <p class="title">YouTube connection failed</p>
        <p class="text">{safe_error}</p>
    </div>
</body>
</html>
"""
        )

    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            GOOGLE_TOKEN_ENDPOINT,
            data={
                "client_id": settings.youtube_oauth_client_id,
                "client_secret": settings.youtube_oauth_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": _youtube_redirect_uri(),
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if token_response.status_code != 200:
        _oauth_states[state] = {**state_data, "error": "Failed to exchange authorization code", "token": None}
        return HTMLResponse("<html><body>YouTube connection failed. You can close this window.</body></html>")

    token_data = token_response.json()
    access_token = token_data.get("access_token")
    if not access_token:
        _oauth_states[state] = {**state_data, "error": "No access token received from YouTube", "token": None}
        return HTMLResponse("<html><body>YouTube connection failed. You can close this window.</body></html>")

    channel_id, channel_title = await _fetch_youtube_channel(access_token)
    upsert_user_youtube_credential(
        user_id,
        access_token=access_token,
        refresh_token=token_data.get("refresh_token"),
        token_type=token_data.get("token_type"),
        scope=token_data.get("scope"),
        expires_at=_expires_at_from_token_response(token_data),
        channel_id=channel_id,
        channel_title=channel_title,
    )

    _oauth_states[state] = {**state_data, "token": "youtube_connected", "error": None}
    electron_url = "comfyrunner://auth?status=youtube_connected"
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>YouTube Connected</title>
    <meta charset="UTF-8">
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue', sans-serif;
            background-color: #030712;
            color: #e5e7eb;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 1rem;
        }}
        .container {{
            width: 100%;
            max-width: 28rem;
            padding: 1.5rem;
            background-color: #111827;
            border: 1px solid #1f2937;
            border-radius: 0.75rem;
        }}
        .header {{
            text-align: center;
            margin-bottom: 1.5rem;
        }}
        .header h1 {{
            font-size: 1.5rem;
            font-weight: 600;
            color: #e5e7eb;
            margin-bottom: 0.5rem;
        }}
        .content {{
            text-align: center;
            padding: 2rem 0;
        }}
        .icon {{
            width: 3rem;
            height: 3rem;
            color: #10b981;
            margin: 0 auto 1rem;
        }}
        .success-title {{
            font-size: 1.125rem;
            font-weight: 600;
            color: #6ee7b7;
            margin-bottom: 0.5rem;
        }}
        .success-message {{
            font-size: 0.875rem;
            color: #9ca3af;
            margin-bottom: 1rem;
        }}
        .redirect-message {{
            font-size: 0.75rem;
            color: #6b7280;
            margin-top: 1rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>YouTube Connection</h1>
        </div>
        <div class="content">
            <svg class="icon" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
            <p class="success-title">YouTube connected successfully!</p>
            <p class="success-message">Your account is now linked for automatic uploads.</p>
            <p class="redirect-message">If prompted, click "Open ComfyRunner". You can then close this window.</p>
        </div>
    </div>
    <script>
        setTimeout(() => {{
            window.location.href = '{electron_url}';
        }}, 900);
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


async def _refresh_youtube_access_token_if_needed(user_id: str) -> dict:
    cred = get_user_youtube_credential(user_id)
    if not cred:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="YouTube account not connected")
    if not is_token_expired(cred.get("expires_at")):
        return cred
    refresh_token = cred.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="YouTube refresh token is missing")

    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            GOOGLE_TOKEN_ENDPOINT,
            data={
                "client_id": settings.youtube_oauth_client_id,
                "client_secret": settings.youtube_oauth_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if token_response.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Failed to refresh YouTube token")
    token_data = token_response.json()
    new_access_token = token_data.get("access_token")
    if not new_access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Failed to refresh YouTube token")
    update_access_token(
        user_id,
        access_token=new_access_token,
        expires_at=_expires_at_from_token_response(token_data),
        refresh_token=token_data.get("refresh_token"),
        scope=token_data.get("scope"),
        token_type=token_data.get("token_type"),
    )
    return get_user_youtube_credential(user_id)


async def youtube_upload_video(
    *,
    user_id: str,
    video_path: str,
    title: str,
    description: Optional[str] = None,
    privacy_status: str = "private",
) -> dict:
    _ensure_youtube_oauth_enabled()
    cred = await _refresh_youtube_access_token_if_needed(user_id)
    access_token = cred.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="YouTube access token missing")

    metadata = {
        "snippet": {
            "title": title,
            "description": description or "",
        },
        "status": {
            "privacyStatus": privacy_status,
        },
    }

    with open(video_path, "rb") as fh:
        files = {
            "metadata": ("metadata", json.dumps(metadata), "application/json; charset=UTF-8"),
            "media": ("video.mp4", fh, "video/mp4"),
        }
        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                f"{YOUTUBE_UPLOAD_ENDPOINT}?part=snippet,status&uploadType=multipart",
                headers={"Authorization": f"Bearer {access_token}"},
                files=files,
            )
    if response.status_code not in (200, 201):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"YouTube upload failed: {response.text[:500]}",
        )
    payload = response.json()
    video_id = payload.get("id")
    return {
        "success": True,
        "video_id": video_id,
        "video_url": f"https://www.youtube.com/watch?v={video_id}" if video_id else None,
        "youtube_response": payload,
    }

