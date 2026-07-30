"""Auth service layer extracted from routes.

PHASE 1 REFACTOR NOTE:
- This module intentionally preserves behavior (including edge cases) from
  `app/routes_auth.py`.
- Route paths, responses, error codes, and side effects must remain unchanged.
"""

import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from fastapi.responses import RedirectResponse, HTMLResponse

from urllib.parse import urlencode

from app.models import (
    UserRegister,
    UserLogin,
    Token,
    User as UserModel,
    EmailConfirmationRequest,
    ResendConfirmationRequest,
    MessageResponse,
)
from app.auth import hash_password, verify_password, create_access_token
from app.repositories.user_repository import (
    get_user_by_email,
    create_user,
    update_user_email_verified,
    get_user_by_verification_token,
    update_user_verification_token,
    get_user_by_id,
    has_auth_provider,
)
from app.email_service import send_confirmation_email
from app.config import settings
from app.deleted_account_cooldown import is_email_on_cooldown


async def register(user_data: UserRegister) -> MessageResponse:
    """
    Register a new user.

    Sends a confirmation email. User must confirm email before logging in.
    Requires acceptance of Terms of Service and Privacy Policy.
    """
    # Validate terms and privacy acceptance
    if not user_data.terms_accepted or not user_data.privacy_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must accept the Terms of Service and Privacy Policy to create an account",
        )

    # Check if user already exists
    existing_user = get_user_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Check deletion cooldown (same email cannot re-register for N days)
    cooldown_ends_at = is_email_on_cooldown(user_data.email)
    if cooldown_ends_at is not None:
        ends_str = cooldown_ends_at.strftime("%Y-%m-%d")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You recently deleted an account linked to this email. You cannot re-register until {ends_str}. If you believe this is an error, contact support.",
        )

    # Generate user ID
    user_id = str(uuid.uuid4())

    # Hash password
    hashed_password = hash_password(user_data.password)

    # Generate email verification token
    verification_token = str(uuid.uuid4())
    token_expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()

    # Set terms and privacy acceptance timestamps (validated above)
    now = datetime.now(timezone.utc)

    # Create user in database (not verified yet)
    create_user(
        user_id,
        user_data.email,
        hashed_password,
        email_verified=False,
        email_verification_token=verification_token,
        email_verification_token_expires=token_expires,
        terms_accepted_at=now,
        privacy_accepted_at=now,
        auth_provider="password",  # Add password auth provider
    )

    # Generate confirmation URL - point to backend, which will redirect to frontend
    # If web_app_url is set, the backend will redirect to web app login page
    # Otherwise, it will show the HTML page for desktop app
    confirmation_url = f"{settings.backend_base_url}/auth/confirm-email?token={verification_token}"

    # Send confirmation email
    try:
        send_confirmation_email(user_data.email, verification_token, confirmation_url)
    except Exception as e:
        # If email fails, we still created the user, but log the error
        print(f"Failed to send confirmation email: {e}")
        # Don't fail registration if email fails - user can request resend

    return MessageResponse(
        message="Registration successful. Please check your email to confirm your account."
    )


async def login(credentials: UserLogin) -> Token:
    """
    Login with email and password.

    Returns a JWT access token. Email must be verified first.

    IMPORTANT: Each login creates a NEW token.
    - Web app and Desktop app are separate clients
    - Each client must login independently to get its own token
    - Tokens should NEVER be shared between clients
    - Backend identifies users via user_id in JWT "sub" claim
    - Subscription/usage limits are enforced per user_id, not per token
    """
    # Find user
    user_record = get_user_by_email(credentials.email)

    if not user_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user has password provider
    if not has_auth_provider(user_record["id"], "password"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account was created with Google. Please sign in with Google instead.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not verify_password(credentials.password, user_record["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if email is verified
    if not user_record.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please confirm your email address before logging in. Check your inbox for the confirmation email.",
        )

    # Create access token
    access_token = create_access_token(data={"sub": user_record["id"]})

    return Token(access_token=access_token)


async def confirm_email_get(token: str):
    """
    Confirm email address using verification token (GET endpoint for email links).
    Redirects to web app login page if web_app_url is configured, otherwise to desktop app.
    """
    # Find user by verification token
    user_record = get_user_by_verification_token(token)

    # Check if web app URL is configured - if so, redirect there
    if settings.web_app_url:
        web_app_base = settings.web_app_url.rstrip("/")

        if not user_record:
            # Invalid token - redirect to web app login with error
            error_params = urlencode({"error": "Invalid or expired confirmation token"})
            return RedirectResponse(url=f"{web_app_base}/login?{error_params}", status_code=302)

        # Check if token is expired
        if user_record.get("email_verification_token_expires"):
            expires_at = datetime.fromisoformat(user_record["email_verification_token_expires"])
            if datetime.now(timezone.utc) > expires_at:
                error_params = urlencode(
                    {
                        "error": "Confirmation token has expired. Please request a new confirmation email."
                    }
                )
                return RedirectResponse(url=f"{web_app_base}/login?{error_params}", status_code=302)

        # Check if already verified
        if user_record.get("email_verified", False):
            # Already verified - redirect to login with success message
            success_params = urlencode(
                {
                    "verified": "true",
                    "message": "Email address is already verified. You can log in.",
                }
            )
            return RedirectResponse(url=f"{web_app_base}/login?{success_params}", status_code=302)

        # Mark email as verified and clear token
        update_user_email_verified(user_record["id"], True)
        update_user_verification_token(user_record["id"], None, None)

        # Success - redirect to web app login with success message
        success_params = urlencode(
            {
                "verified": "true",
                "message": "Email address confirmed successfully. You can now log in.",
            }
        )
        return RedirectResponse(url=f"{web_app_base}/login?{success_params}", status_code=302)

    # Desktop app flow - use HTML page
    redirect_params = {}

    if not user_record:
        # Invalid token - redirect to HTML error page
        redirect_params = {"status": "error", "message": "Invalid or expired confirmation token"}
        error_url = f"{settings.backend_base_url}/auth/email-confirmation-success?{urlencode(redirect_params)}"
        return RedirectResponse(url=error_url, status_code=302)

    # Check if token is expired
    if user_record.get("email_verification_token_expires"):
        expires_at = datetime.fromisoformat(user_record["email_verification_token_expires"])
        if datetime.now(timezone.utc) > expires_at:
            redirect_params = {
                "status": "error",
                "message": "Confirmation token has expired. Please request a new confirmation email.",
            }
            error_url = f"{settings.backend_base_url}/auth/email-confirmation-success?{urlencode(redirect_params)}"
            return RedirectResponse(url=error_url, status_code=302)

    # Check if already verified
    if user_record.get("email_verified", False):
        redirect_params = {
            "status": "success",
            "message": "Email address is already verified. You can log in.",
        }
        success_url = f"{settings.backend_base_url}/auth/email-confirmation-success?{urlencode(redirect_params)}"
        return RedirectResponse(url=success_url, status_code=302)

    # Mark email as verified and clear token
    update_user_email_verified(user_record["id"], True)
    update_user_verification_token(user_record["id"], None, None)

    # Success - redirect to HTML success page in browser
    redirect_params = {
        "status": "success",
        "message": "Email address confirmed successfully. You can now log in.",
    }
    # Redirect to HTML success page (browser will show this)
    success_url = f"{settings.backend_base_url}/auth/email-confirmation-success?{urlencode(redirect_params)}"
    return RedirectResponse(url=success_url, status_code=302)


async def email_confirmation_success_page(template_path: Path) -> HTMLResponse:
    """
    Display email confirmation success/error page in browser.
    This page is shown when user clicks the email confirmation link.
    """
    # Read the HTML template file
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    return HTMLResponse(content=html_content)


async def confirm_email_post(request: EmailConfirmationRequest) -> MessageResponse:
    """
    Confirm email address using verification token (POST endpoint for API calls).
    """
    # Find user by verification token
    user_record = get_user_by_verification_token(request.token)

    if not user_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired confirmation token"
        )

    # Check if token is expired
    if user_record.get("email_verification_token_expires"):
        expires_at = datetime.fromisoformat(user_record["email_verification_token_expires"])
        if datetime.now(timezone.utc) > expires_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Confirmation token has expired. Please request a new confirmation email.",
            )

    # Check if already verified
    if user_record.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email address is already verified"
        )

    # Mark email as verified and clear token
    update_user_email_verified(user_record["id"], True)
    update_user_verification_token(user_record["id"], None, None)

    return MessageResponse(message="Email address confirmed successfully. You can now log in.")


async def resend_confirmation(request: ResendConfirmationRequest) -> MessageResponse:
    """
    Resend confirmation email. Has a 5-minute cooldown between requests.
    """
    # Find user
    user_record = get_user_by_email(request.email)

    if not user_record:
        # Don't reveal if email exists or not (security best practice)
        return MessageResponse(
            message="If an account with this email exists and is not verified, a confirmation email has been sent."
        )

    # Check if already verified
    if user_record.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email address is already verified"
        )

    # Generate new verification token
    verification_token = str(uuid.uuid4())
    token_expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()

    # Update token in database
    update_user_verification_token(user_record["id"], verification_token, token_expires)

    # Generate confirmation URL - point to backend, which will redirect to frontend
    # If web_app_url is set, the backend will redirect to web app login page
    # Otherwise, it will show the HTML page for desktop app
    confirmation_url = f"{settings.backend_base_url}/auth/confirm-email?token={verification_token}"

    # Send confirmation email
    try:
        send_confirmation_email(request.email, verification_token, confirmation_url)
    except Exception as e:
        print(f"Failed to send confirmation email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send confirmation email. Please try again later.",
        )

    return MessageResponse(message="Confirmation email has been sent. Please check your inbox.")


async def get_current_user_info(current_user: dict) -> UserModel:
    """
    Get current authenticated user information.

    Requires a valid JWT token in the Authorization header.
    """
    # Check if user is deleted
    user_record = get_user_by_id(current_user["id"])
    if not user_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return UserModel(
        id=current_user["id"],
        email=current_user["email"],
        email_verified=current_user.get("email_verified", False),
    )

