"""Account routes extracted from routes_auth.

PHASE 2 MECHANICAL SPLIT:
- No route path / request / response / dependency / side-effect changes.
"""

from fastapi import APIRouter, Depends

from app.models import AccountDeletionRequest, AccountDeletionRequirements, MessageResponse
from app.auth import get_current_user
from app import account_service


router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/account/delete/requirements", response_model=AccountDeletionRequirements, tags=["auth"])
async def get_account_deletion_requirements(current_user: dict = Depends(get_current_user)):
    """
    Get account deletion requirements for the current user.

    Returns what authentication methods are required and available for account deletion.
    """
    return await account_service.get_account_deletion_requirements(current_user)


@router.delete("/account", response_model=MessageResponse)
async def delete_account(
    request: AccountDeletionRequest,
    current_user: dict = Depends(get_current_user),
):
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
    return await account_service.delete_account(request, current_user)

