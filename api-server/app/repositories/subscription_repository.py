"""Subscription repository.

Extracted from `app/database.py` (mechanical refactor; no semantic changes).
"""

import logging
from typing import Optional
from datetime import datetime, timezone

from app.database import get_db_session
from app.db_models import User, Subscription

logger = logging.getLogger(__name__)


def get_active_user_subscription(user_id: str) -> Optional[dict]:
    """
    Get user's ACTIVE subscription details (only status = 'active' subscriptions).

    Enforces invariant: only one active subscription per user at any time.
    - Queries only subscriptions with status = 'active'
    - Orders by created_at DESC (most recent first)
    - Selects exactly one row (the most recent active subscription)

    Canceled subscriptions (status = 'cancelled') are excluded - they are kept for history but not used for active logic.
    """
    with get_db_session() as session:
        # Query only active subscriptions, ordered by most recent first
        subscription = (
            session.query(Subscription)
            .filter(
                Subscription.user_id == user_id,
                Subscription.status == "active",  # ONLY 'active' status - cancelled subscriptions are excluded
            )
            .order_by(Subscription.created_at.desc())
            .first()
        )

        if subscription:
            result = {
                "subscription_plan": subscription.plan,
                "subscription_status": subscription.status,
                "stripe_subscription_id": subscription.stripe_subscription_id,
                "stripe_customer_id": subscription.stripe_customer_id,
                "current_period_start": subscription.current_period_start.isoformat()
                if subscription.current_period_start
                else None,
                "current_period_end": subscription.current_period_end.isoformat()
                if subscription.current_period_end
                else None,
                "cancel_at": subscription.cancel_at.isoformat() if subscription.cancel_at else None,
                "stripe_price_id": subscription.stripe_price_id,
            }
            logger.info(
                f"Selected active subscription for user {user_id}: "
                f"stripe_subscription_id={subscription.stripe_subscription_id}, "
                f"plan={subscription.plan}, "
                f"created_at={subscription.created_at.isoformat() if subscription.created_at else None}"
            )
            return result

        # No active subscription (trial user or only canceled subscriptions exist)
        logger.debug(f"No active subscription found for user {user_id}")
        return None


def get_user_subscription(user_id: str) -> Optional[dict]:
    """
    Get user subscription details (any subscription, including canceled ones).
    For active logic, use get_active_user_subscription() instead.
    This function is kept for backward compatibility and historical queries.
    """
    with get_db_session() as session:
        subscription = session.query(Subscription).filter(Subscription.user_id == user_id).first()

        if subscription:
            return {
                "subscription_plan": subscription.plan,
                "subscription_status": subscription.status,
                "stripe_subscription_id": subscription.stripe_subscription_id,
                "stripe_customer_id": subscription.stripe_customer_id,
                "current_period_start": subscription.current_period_start.isoformat()
                if subscription.current_period_start
                else None,
                "current_period_end": subscription.current_period_end.isoformat()
                if subscription.current_period_end
                else None,
                "cancel_at": subscription.cancel_at.isoformat() if subscription.cancel_at else None,
                "stripe_price_id": subscription.stripe_price_id,
            }

        # No subscription (trial user)
        return None


def _update_user_plan_from_subscription(
    user_id: str, subscription_status: Optional[str], subscription_plan: Optional[str]
) -> None:
    """
    Update user.plan field based on subscription status and plan.

    Rules:
    - If subscription status is "active" and plan is set → user.plan = plan
    - If subscription status is "past_due" and plan is set → user.plan = plan (grace period)
    - If subscription status is "cancelled" or None → user.plan = None (trial)
    - If no active subscription → user.plan = None (trial)

    Args:
        user_id: User ID to update
        subscription_status: Subscription status ("active", "past_due", "cancelled", etc.)
        subscription_plan: Subscription plan ("basic", "plus", "pro")
    """
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            logger.warning(f"Cannot update plan for user {user_id}: user not found")
            return

        # Determine resolved plan based on subscription status
        if subscription_status in ("active", "past_due") and subscription_plan:
            # User has active or past_due subscription - use subscription plan
            new_plan = subscription_plan
        else:
            # User has no active subscription (cancelled, expired, or no subscription) - set to None (trial)
            new_plan = None

        # Only update if plan changed
        if user.plan != new_plan:
            old_plan = user.plan
            user.plan = new_plan
            session.commit()
            logger.info(
                f"Updated user.plan for user {user_id}: {old_plan} → {new_plan} "
                f"(subscription_status={subscription_status}, subscription_plan={subscription_plan})"
            )


def update_user_subscription(
    user_id: str,
    plan: Optional[str] = None,
    status: Optional[str] = None,
    stripe_subscription_id: Optional[str] = None,
    stripe_customer_id: Optional[str] = None,
    stripe_price_id: Optional[str] = None,
    current_period_start: Optional[str] = None,
    current_period_end: Optional[str] = None,
    cancel_at: Optional[str] = None,
) -> None:
    """
    Update or create user subscription information.

    IMPORTANT: Subscriptions are matched by stripe_subscription_id, NOT by user_id.
    This ensures:
    - Canceled subscriptions are never updated (they have different stripe_subscription_id)
    - New subscriptions after cancellation create new rows (preserving history)
    - Multiple subscriptions per user are supported (historical records)

    Rules:
    - If stripe_subscription_id exists → update that row (if not cancelled)
    - If stripe_subscription_id does not exist → insert new row
    - Canceled subscriptions (status='cancelled') are NEVER updated
    """
    if not stripe_subscription_id:
        logger.warning(
            f"Cannot create/update subscription for user {user_id} without stripe_subscription_id"
        )
        return

    with get_db_session() as session:
        # Match by stripe_subscription_id (not user_id) to preserve subscription history
        subscription = (
            session.query(Subscription)
            .filter(Subscription.stripe_subscription_id == stripe_subscription_id)
            .first()
        )

        if not subscription:
            # Subscription with this stripe_subscription_id doesn't exist → INSERT new row
            # ENFORCE INVARIANT: If inserting a new ACTIVE subscription, cancel all other active subscriptions for this user
            if status == "active":
                # Find all other active subscriptions for this user and mark them as cancelled
                other_active_subscriptions = (
                    session.query(Subscription)
                    .filter(
                        Subscription.user_id == user_id,
                        Subscription.status == "active",
                        Subscription.stripe_subscription_id
                        != stripe_subscription_id,  # Exclude the one we're about to create
                    )
                    .all()
                )

                if other_active_subscriptions:
                    cancelled_count = 0
                    for other_sub in other_active_subscriptions:
                        other_sub.status = "cancelled"
                        cancelled_count += 1
                        logger.info(
                            f"Auto-cancelled previous active subscription for user {user_id}: "
                            f"stripe_subscription_id={other_sub.stripe_subscription_id}, "
                            f"plan={other_sub.plan}, "
                            f"created_at={other_sub.created_at.isoformat() if other_sub.created_at else None}"
                        )
                    logger.info(
                        f"Marked {cancelled_count} previous active subscription(s) as cancelled for user {user_id}"
                    )

            # Parse timestamps
            period_start_dt = None
            period_end_dt = None
            if current_period_start:
                try:
                    period_start_dt = datetime.fromisoformat(
                        current_period_start.replace("Z", "+00:00")
                    )
                    if period_start_dt.tzinfo is None:
                        period_start_dt = period_start_dt.replace(tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    logger.warning(f"Invalid current_period_start format: {current_period_start}")
            if current_period_end:
                try:
                    period_end_dt = datetime.fromisoformat(current_period_end.replace("Z", "+00:00"))
                    if period_end_dt.tzinfo is None:
                        period_end_dt = period_end_dt.replace(tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    logger.warning(f"Invalid current_period_end format: {current_period_end}")

            # Parse cancel_at timestamp if provided
            cancel_at_dt = None
            if cancel_at:
                try:
                    cancel_at_dt = datetime.fromisoformat(cancel_at.replace("Z", "+00:00"))
                    if cancel_at_dt.tzinfo is None:
                        cancel_at_dt = cancel_at_dt.replace(tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    logger.warning(f"Invalid cancel_at format: {cancel_at}")

            # Create new subscription row
            subscription = Subscription(
                user_id=user_id,
                stripe_customer_id=stripe_customer_id,
                stripe_subscription_id=stripe_subscription_id,
                stripe_price_id=stripe_price_id,
                plan=plan,
                status=status,
                current_period_start=period_start_dt,
                current_period_end=period_end_dt,
                cancel_at=cancel_at_dt,
            )
            session.add(subscription)
            session.commit()
            logger.info(
                f"Created new subscription row for user {user_id}: "
                f"stripe_subscription_id={stripe_subscription_id}, "
                f"plan={plan}, "
                f"status={status}"
            )

            # Update user.plan based on new subscription
            _update_user_plan_from_subscription(user_id, status, plan)
            return

        # Subscription with this stripe_subscription_id exists → UPDATE it
        # BUT: Never update fully canceled subscriptions (they are historical records)
        # However, we DO allow updating cancel_at for active subscriptions that are being canceled
        # When user cancels through Stripe portal, status is still "active" but cancel_at is set to current_period_end
        if subscription.status == "cancelled":
            # Only allow updating cancel_at for cancelled subscriptions if we're explicitly updating it
            # This handles edge cases where webhooks arrive out of order
            if cancel_at is not None:
                try:
                    cancel_at_dt = datetime.fromisoformat(cancel_at.replace("Z", "+00:00"))
                    if cancel_at_dt.tzinfo is None:
                        cancel_at_dt = cancel_at_dt.replace(tzinfo=timezone.utc)
                    subscription.cancel_at = cancel_at_dt
                    session.commit()
                    logger.info(
                        f"Updated cancel_at for cancelled subscription {stripe_subscription_id}: {cancel_at}"
                    )
                except (ValueError, AttributeError):
                    logger.warning(f"Invalid cancel_at format: {cancel_at}")
                return

            # If trying to change status from cancelled to something else, this shouldn't happen
            if status != "cancelled":
                logger.warning(
                    f"Attempted to update cancelled subscription {stripe_subscription_id} for user {user_id} "
                    f"with new status {status}. Cancelled subscriptions are historical records and cannot be reactivated this way."
                )
                return

        # Update existing active subscription
        # ENFORCE INVARIANT: If updating status to 'active', cancel all other active subscriptions for this user
        if status == "active" and subscription.status != "active":
            # This subscription is being activated - cancel all other active subscriptions
            other_active_subscriptions = (
                session.query(Subscription)
                .filter(
                    Subscription.user_id == user_id,
                    Subscription.status == "active",
                    Subscription.stripe_subscription_id
                    != stripe_subscription_id,  # Exclude the one we're updating
                )
                .all()
            )

            if other_active_subscriptions:
                cancelled_count = 0
                for other_sub in other_active_subscriptions:
                    other_sub.status = "cancelled"
                    cancelled_count += 1
                    logger.info(
                        f"Auto-cancelled previous active subscription for user {user_id}: "
                        f"stripe_subscription_id={other_sub.stripe_subscription_id}, "
                        f"plan={other_sub.plan}, "
                        f"created_at={other_sub.created_at.isoformat() if other_sub.created_at else None}"
                    )
                logger.info(
                    f"Marked {cancelled_count} previous active subscription(s) as cancelled for user {user_id}"
                )

        if plan is not None:
            subscription.plan = plan
        if status is not None:
            subscription.status = status
        if stripe_customer_id is not None:
            subscription.stripe_customer_id = stripe_customer_id
        if stripe_price_id is not None:
            subscription.stripe_price_id = stripe_price_id
        if current_period_start is not None:
            try:
                period_start_dt = datetime.fromisoformat(current_period_start.replace("Z", "+00:00"))
                if period_start_dt.tzinfo is None:
                    period_start_dt = period_start_dt.replace(tzinfo=timezone.utc)
                subscription.current_period_start = period_start_dt
            except (ValueError, AttributeError):
                logger.warning(f"Invalid current_period_start format: {current_period_start}")
        if current_period_end is not None:
            try:
                period_end_dt = datetime.fromisoformat(current_period_end.replace("Z", "+00:00"))
                if period_end_dt.tzinfo is None:
                    period_end_dt = period_end_dt.replace(tzinfo=timezone.utc)
                subscription.current_period_end = period_end_dt
            except (ValueError, AttributeError):
                logger.warning(f"Invalid current_period_end format: {current_period_end}")
        # Always update cancel_at if provided
        # This ensures we capture when user cancels through Stripe portal
        if cancel_at is not None:
            try:
                cancel_at_dt = datetime.fromisoformat(cancel_at.replace("Z", "+00:00"))
                if cancel_at_dt.tzinfo is None:
                    cancel_at_dt = cancel_at_dt.replace(tzinfo=timezone.utc)
                subscription.cancel_at = cancel_at_dt
                logger.debug(
                    f"Updated cancel_at to {cancel_at} for subscription {stripe_subscription_id}"
                )
            except (ValueError, AttributeError):
                logger.warning(f"Invalid cancel_at format: {cancel_at}")
        elif cancel_at is None and status == "active":
            # If cancel_at is explicitly None and status is active, clear cancel_at
            # This handles reactivation (undo cancellation)
            subscription.cancel_at = None
            logger.debug(
                f"Cleared cancel_at for subscription {stripe_subscription_id} (reactivated)"
            )

        session.commit()
        logger.info(
            f"Updated subscription {stripe_subscription_id} for user {user_id}: "
            f"plan={plan}, status={status}, cancel_at={cancel_at}"
        )

        # Update user.plan based on updated subscription
        # Use the final status and plan values (after all updates)
        # Access the actual values, not the Column objects
        final_status = str(subscription.status) if subscription.status else None
        final_plan = str(subscription.plan) if subscription.plan else None
        _update_user_plan_from_subscription(user_id, final_status, final_plan)


def get_user_by_stripe_subscription_id(stripe_subscription_id: str) -> Optional[dict]:
    """Get user by Stripe subscription ID."""
    with get_db_session() as session:
        subscription = (
            session.query(Subscription)
            .filter(Subscription.stripe_subscription_id == stripe_subscription_id)
            .first()
        )

        if not subscription:
            return None

        user = subscription.user
        return {
            "id": user.id,
            "email": user.email,
            "hashed_password": user.hashed_password,
            "email_verified": user.email_verified,
            "email_verification_token": user.email_verification_token,
            "email_verification_token_expires": user.email_verification_token_expires.isoformat()
            if user.email_verification_token_expires
            else None,
            "subscription_plan": subscription.plan,
            "subscription_status": subscription.status,
            "stripe_subscription_id": subscription.stripe_subscription_id,
            "stripe_customer_id": subscription.stripe_customer_id,
            "stripe_price_id": subscription.stripe_price_id,
            "current_period_start": subscription.current_period_start.isoformat()
            if subscription.current_period_start
            else None,
            "current_period_end": subscription.current_period_end.isoformat()
            if subscription.current_period_end
            else None,
            "cancel_at": subscription.cancel_at.isoformat() if subscription.cancel_at else None,
        }


def get_user_by_stripe_customer_id(stripe_customer_id: str) -> Optional[dict]:
    """Get user by Stripe customer ID (returns user from most recent active subscription)."""
    if not stripe_customer_id:
        return None

    with get_db_session() as session:
        # Find most recent active subscription for this customer
        subscription = (
            session.query(Subscription)
            .filter(
                Subscription.stripe_customer_id == stripe_customer_id,
                Subscription.status == "active",
            )
            .order_by(Subscription.created_at.desc())
            .first()
        )

        if not subscription:
            # Fallback: find any subscription (including cancelled) for this customer
            subscription = (
                session.query(Subscription)
                .filter(Subscription.stripe_customer_id == stripe_customer_id)
                .order_by(Subscription.created_at.desc())
                .first()
            )

        if not subscription:
            return None

        user = subscription.user
        return {
            "id": user.id,
            "email": user.email,
            "hashed_password": user.hashed_password,
            "email_verified": user.email_verified,
            "email_verification_token": user.email_verification_token,
            "email_verification_token_expires": user.email_verification_token_expires.isoformat()
            if user.email_verification_token_expires
            else None,
            "subscription_plan": subscription.plan,
            "subscription_status": subscription.status,
            "stripe_subscription_id": subscription.stripe_subscription_id,
            "stripe_customer_id": subscription.stripe_customer_id,
            "stripe_price_id": subscription.stripe_price_id,
            "current_period_start": subscription.current_period_start.isoformat()
            if subscription.current_period_start
            else None,
            "current_period_end": subscription.current_period_end.isoformat()
            if subscription.current_period_end
            else None,
            "cancel_at": subscription.cancel_at.isoformat() if subscription.cancel_at else None,
        }

