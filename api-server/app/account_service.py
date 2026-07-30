"""Account service layer extracted from routes.

PHASE 1 REFACTOR NOTE:
- This module intentionally preserves behavior (including edge cases) from
  `app/routes_auth.py`.
- Route paths, responses, error codes, and side effects must remain unchanged.
"""

from datetime import timedelta

from fastapi import HTTPException, status

from app.models import AccountDeletionRequest, AccountDeletionRequirements, MessageResponse
from app.db_models import User
from app.auth import verify_password
from app.repositories.user_repository import (
    get_user_by_id,
    has_auth_provider,
    is_user_reauthenticated,
)
from app.database import get_db_session
from app.email_service import send_account_deletion_confirmation_email
from app.services.account_deletion_service import delete_user_account


async def get_account_deletion_requirements(current_user: dict) -> AccountDeletionRequirements:
    """
    Get account deletion requirements for the current user.

    Returns what authentication methods are required and available for account deletion.
    """
    user_id = current_user["id"]

    # Get user record
    user_record = get_user_by_id(user_id)
    if not user_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Check auth providers
    has_password = has_auth_provider(user_id, "password")
    has_google = has_auth_provider(user_id, "google")

    # Check reauth status
    reauth_valid = is_user_reauthenticated(user_id, max_age_minutes=5)

    # Get reauth expiration time
    reauth_expires_at = None
    if reauth_valid:
        with get_db_session() as session:
            user = session.query(User).filter(User.id == user_id).first()
            if user and user.reauthenticated_at:
                expires = user.reauthenticated_at + timedelta(minutes=5)
                reauth_expires_at = expires.isoformat()

    # Determine allowed methods
    allowed_methods = []
    if has_password:
        allowed_methods.append("password")
    if has_google:
        allowed_methods.append("google")

    return AccountDeletionRequirements(
        requires_password=has_password,
        requires_oauth_reauth=has_google and not reauth_valid,
        allowed_methods=allowed_methods,
        reauth_valid=reauth_valid,
        reauth_expires_at=reauth_expires_at,
    )


async def delete_account(request: AccountDeletionRequest, current_user: dict) -> MessageResponse:
    """
    Delete user account (soft delete with re-authentication).

    This endpoint:
    1. Requires password re-authentication (for password users) OR OAuth re-authentication (for OAuth users)
    2. Cancels active Stripe subscriptions
    3. Deactivates all workflows
    4. Anonymizes personal data
    5. Sets deleted_at timestamp (soft delete)
    6. Sends confirmation email

    IMPORTANT: This endpoint is only available in the web app, not the desktop app.
    """
    user_id = current_user["id"]

    # Get user record for verification
    user_record = get_user_by_id(user_id)
    if not user_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Check if user is already deleted
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if user and user.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Account has already been deleted"
            )

    # Get deletion requirements
    has_password = has_auth_provider(user_id, "password")
    has_google = has_auth_provider(user_id, "google")

    # Validate authentication method
    auth_method_used = None
    if request.password:
        auth_method_used = "password"
    elif is_user_reauthenticated(user_id, max_age_minutes=5):
        auth_method_used = "google"

    # Determine required authentication
    if has_password and has_google:
        # User has both - require at least one valid method
        if not auth_method_used:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AUTHENTICATION_REQUIRED",
                headers={"X-Error-Code": "AUTHENTICATION_REQUIRED"},
            )
    elif has_password:
        # Password-only user
        if not request.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PASSWORD_REQUIRED",
                headers={"X-Error-Code": "PASSWORD_REQUIRED"},
            )
        auth_method_used = "password"
    elif has_google:
        # OAuth-only user
        if not is_user_reauthenticated(user_id, max_age_minutes=5):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="REAUTH_REQUIRED",
                headers={"X-Error-Code": "REAUTH_REQUIRED"},
            )
        auth_method_used = "google"
    else:
        # No auth provider found
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="NO_AUTH_METHOD",
            headers={"X-Error-Code": "NO_AUTH_METHOD"},
        )

    # Verify password if password method is used
    if auth_method_used == "password":
        if not user_record.get("hashed_password"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PASSWORD_NOT_SET",
                headers={"X-Error-Code": "PASSWORD_NOT_SET"},
            )

        if not verify_password(request.password, user_record["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="INVALID_PASSWORD",
                headers={"X-Error-Code": "INVALID_PASSWORD"},
            )

    # Verify reauth freshness for OAuth (already checked above, but double-check)
    if auth_method_used == "google":
        if not is_user_reauthenticated(user_id, max_age_minutes=5):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="REAUTH_EXPIRED",
                headers={"X-Error-Code": "REAUTH_EXPIRED"},
            )

    # Store original email before deletion (for confirmation email)
    original_email = user_record["email"]

    # Perform account deletion
    try:
        delete_user_account(user_id)

        # Send confirmation email
        try:
            send_account_deletion_confirmation_email(original_email)
        except Exception as e:
            # Log but don't fail deletion if email fails
            # NOTE: Preserved from routes_auth.py (logger is not defined here intentionally).
            logger.warning(f"Failed to send deletion confirmation email to {original_email}: {e}")  # type: ignore[name-defined]

        return MessageResponse(
            message="Your account has been successfully deleted. All personal data has been anonymized and active subscriptions have been cancelled."
        )
    except Exception as e:
        import logging

        logger = logging.getLogger(__name__)
        logger.error(f"Error deleting account for user {user_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while deleting your account. Please try again or contact support.",
        )

