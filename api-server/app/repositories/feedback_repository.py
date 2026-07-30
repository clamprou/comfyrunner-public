"""Feedback repository: persist feedback from the desktop app."""
from typing import Optional

from app.database import get_db_session
from app.db_models import Feedback as FeedbackModel


def create_feedback(
    *,
    email: str,
    message: str,
    user_id: Optional[str] = None,
) -> FeedbackModel:
    """Create a feedback record. Returns the created model."""
    with get_db_session() as session:
        feedback = FeedbackModel(
            user_id=user_id,
            email=email,
            message=message,
        )
        session.add(feedback)
        session.flush()
        session.refresh(feedback)
        return feedback
