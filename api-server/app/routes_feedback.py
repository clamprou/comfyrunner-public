"""Feedback routes: POST /feedback from desktop app → store in DB → send notification email."""
from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user_optional
from app.config import settings
from app.email_service import send_feedback_notification_email
from app.models import FeedbackRequest, MessageResponse
from app.repositories.feedback_repository import create_feedback

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=MessageResponse)
async def submit_feedback(
    body: FeedbackRequest,
    current_user: dict | None = Depends(get_current_user_optional),
):
    """
    Submit feedback from the desktop app.

    If the user is authenticated, their email is used and stored with user_id.
    If not authenticated, `email` in the body is required.

    Flow: Store in DB → Send notification email to ComfyRunner domain.
    """
    message = (body.message or "").strip()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message is required",
        )

    if current_user:
        email = current_user.get("email") or ""
        user_id = current_user.get("id")
    else:
        if not body.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is required when not logged in",
            )
        email = body.email.strip()
        user_id = None

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is required",
        )

    feedback = create_feedback(email=email, message=message, user_id=user_id)

    try:
        send_feedback_notification_email(
            to_email=settings.feedback_notification_email,
            sender_email=email,
            message=message,
            user_id=user_id,
        )
    except Exception:
        # Feedback is already stored; log and return success so user is not blocked
        pass

    return MessageResponse(message="Thank you! Your feedback has been submitted.")
