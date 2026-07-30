"""Account deletion orchestration service.

Mechanical extraction of business orchestration out of repositories.
Preserves behavior, error messages, and side effects from the previous
`user_repository.delete_user_account()` implementation.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.clients import stripe_client, workflow_server_client
from app.database import get_db_session
from app.deleted_account_cooldown import add_cooldown_for_email
from app.repositories import user_repository

logger = logging.getLogger(__name__)


def delete_user_account(user_id: str) -> None:
    """
    Soft-delete a user account by setting deleted_at timestamp.

    This function:
    1. Sets deleted_at timestamp (soft delete)
    2. Anonymizes personal data (email, password, tokens)
    3. Cancels active Stripe subscriptions
    4. Deactivates all workflows
    5. Revokes access by setting plan to None

    Args:
        user_id: User ID to delete
    """
    with get_db_session() as session:
        user = user_repository._get_user_model(session, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Check if already deleted
        if user.deleted_at:
            logger.warning(f"User {user_id} is already deleted")
            return

        original_email = user.email
        now = datetime.now(timezone.utc)

        # 1. Cancel active Stripe subscriptions
        try:
            if stripe_client.is_configured():
                active_subscriptions = user_repository._get_active_subscriptions_for_account_deletion(
                    session, user_id
                )

                for subscription in active_subscriptions:
                    if subscription.stripe_subscription_id:
                        try:
                            stripe_client.cancel_subscription(subscription.stripe_subscription_id)
                            logger.info(
                                f"Cancelled Stripe subscription {subscription.stripe_subscription_id} for user {user_id}"
                            )
                        except stripe_client.StripeCancellationError as e:
                            logger.warning(
                                f"Failed to cancel Stripe subscription {subscription.stripe_subscription_id}: {e}"
                            )

                        # Mark as cancelled in database
                        subscription.status = "cancelled"
        except Exception as e:
            logger.warning(f"Error cancelling Stripe subscriptions for user {user_id}: {e}")

        # 2. Deactivate all workflows
        try:
            response = workflow_server_client.deactivate_all_workflows(user_id)
            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    logger.info(f"Deactivated {result.get('count', 0)} workflow(s) for user {user_id}")
        except Exception as e:
            logger.warning(f"Error deactivating workflows for user {user_id}: {e}")

        # 3. Record cooldown (hashed email) so same identity cannot re-register for N days
        try:
            add_cooldown_for_email(original_email)
        except Exception as e:
            logger.warning(f"Failed to add deletion cooldown for user {user_id}: {e}")

        # 4. Anonymize personal data and 5. Set deleted_at timestamp (soft delete)
        user_repository._anonymize_and_soft_delete_user(session, user, user_id, now)

        session.commit()
        logger.info(f"Soft-deleted user account {user_id} (original email: {original_email})")

