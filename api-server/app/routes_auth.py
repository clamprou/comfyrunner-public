"""Authentication routes: register, login, and user info."""
from pathlib import Path
from fastapi import APIRouter, Depends, status, Query
from app.models import (
    UserRegister, UserLogin, Token, User as UserModel, 
    EmailConfirmationRequest, ResendConfirmationRequest, MessageResponse
)
from app.auth import get_current_user

from app import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# Templates directory
TEMPLATES_DIR = Path(__file__).parent / "templates"


@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister):
    """
    Register a new user.
    
    Sends a confirmation email. User must confirm email before logging in.
    Requires acceptance of Terms of Service and Privacy Policy.
    """
    return await auth_service.register(user_data)


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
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
    return await auth_service.login(credentials)


@router.get("/confirm-email")
async def confirm_email(token: str = Query(..., description="Email verification token")):
    """
    Confirm email address using verification token (GET endpoint for email links).
    Redirects to web app login page if web_app_url is configured, otherwise to desktop app.
    """
    return await auth_service.confirm_email_get(token)


@router.get("/email-confirmation-success")
async def email_confirmation_success_page(
    status: str = Query(None, description="Status: success or error"),
    message: str = Query(None, description="Status message")
):
    """
    Display email confirmation success/error page in browser.
    This page is shown when user clicks the email confirmation link.
    """
    template_path = TEMPLATES_DIR / "email_confirmation_success.html"
    return await auth_service.email_confirmation_success_page(template_path)


@router.post("/confirm-email", response_model=MessageResponse)
async def confirm_email_post(request: EmailConfirmationRequest):
    """
    Confirm email address using verification token (POST endpoint for API calls).
    """
    return await auth_service.confirm_email_post(request)


@router.post("/resend-confirmation", response_model=MessageResponse)
async def resend_confirmation(request: ResendConfirmationRequest):
    """
    Resend confirmation email. Has a 5-minute cooldown between requests.
    """
    return await auth_service.resend_confirmation(request)


@router.get("/me", response_model=UserModel)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """
    Get current authenticated user information.
    
    Requires a valid JWT token in the Authorization header.
    """
    return await auth_service.get_current_user_info(current_user)

