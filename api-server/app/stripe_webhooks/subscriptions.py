import stripe
from datetime import datetime, timezone

from app.stripe_cache import get_price_metadata
from app.stripe_service import logger, _get_plan_from_price_id, _find_user_from_subscription
from app.repositories.subscription_repository import update_user_subscription
from app.repositories.stripe_event_repository import mark_stripe_event_processed

from .guards import _should_process_subscription_event


def _handle_subscription_created(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Subscription was created (e.g., manually in Stripe Dashboard)
    # This is the source of truth for subscriptions created outside our app
    subscription = data
    subscription_id = subscription["id"]
    customer_id = subscription.get("customer")

    logger.info(
        "Stripe webhook: processing customer.subscription.created",
        extra={
            "event_id": event_id,
            "event_type": event_type,
            "subscription_id": subscription_id,
            "customer_id": customer_id,
            "status": subscription.get('status')
        },
    )

    # Check event ordering - don't process if event is older than current subscription state
    if not _should_process_subscription_event(event, subscription_id):
        logger.info(
            "Stripe webhook: skipping out-of-order event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "reason": "out_of_order_event",
            },
        )
        return True  # Return True to acknowledge receipt, but don't process

    # Find user using multiple strategies
    subscription_metadata = subscription.get("metadata", {})
    user_id, user = _find_user_from_subscription(subscription_id, customer_id, subscription_metadata)

    if not user_id:
        logger.warning(
            "Stripe webhook: user not found for subscription, subscription will not be synced",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "subscription_metadata": subscription_metadata,
                "reason": "user_not_found",
                "action_required": "Add 'user_id' to subscription metadata when creating manually in Stripe",
            },
        )
        # Don't return False - acknowledge receipt but log the issue
        # The subscription exists in Stripe but we can't link it to a user
        if event_id:
            mark_stripe_event_processed(event_id)
        return True

    # Derive price_id from subscription object
    price_id = None
    if subscription.get("items") and len(subscription["items"]["data"]) > 0:
        price_id = subscription["items"]["data"][0].get("price", {}).get("id")

    # Derive plan from price_id (compare to configured price IDs)
    plan = _get_plan_from_price_id(price_id) if price_id else None

    # Try to get plan from price metadata as fallback
    if price_id:
        price_metadata = get_price_metadata(price_id) or {}
        plan = price_metadata.get("plan", plan)

    # Fallback to subscription metadata if still not available
    if not plan:
        plan = subscription_metadata.get("plan")

    # Map Stripe status to our status
    status = subscription["status"]
    if status in ["active", "trialing"]:
        our_status = "active"
    elif status == "past_due":
        our_status = "past_due"
    elif status in ["canceled", "cancelled"]:
        our_status = "cancelled"
    elif status == "unpaid":
        our_status = "unpaid"
    else:
        our_status = status or "expired"

    # Calculate dates (Stripe timestamps are Unix timestamps, convert to UTC datetime)
    current_period_start = None
    current_period_end = None
    if subscription.get("current_period_start"):
        current_period_start = datetime.fromtimestamp(subscription["current_period_start"], tz=timezone.utc)
    if subscription.get("current_period_end"):
        current_period_end = datetime.fromtimestamp(subscription["current_period_end"], tz=timezone.utc)
    cancel_at = None
    cancel_at_timestamp = subscription.get("cancel_at")
    if cancel_at_timestamp:
        cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)

    # Check if this is a new subscription (upsert) or update
    from app.repositories.subscription_repository import get_user_by_stripe_subscription_id

    existing_sub = get_user_by_stripe_subscription_id(subscription_id)
    is_upsert = existing_sub is None

    logger.info(
        "Stripe webhook: processing subscription.created",
        extra={
            "event_id": event_id,
            "event_type": event_type,
            "subscription_id": subscription_id,
            "customer_id": customer_id,
            "user_id": user_id,
            "status": our_status,
            "plan": plan,
            "price_id": price_id,
            "operation": "upsert" if is_upsert else "update",
        },
    )

    # Upsert subscription (will create if doesn't exist, update if it does)
    try:
        update_user_subscription(
            user_id=user_id,
            plan=plan,
            status=our_status,
            stripe_subscription_id=subscription_id,
            stripe_customer_id=customer_id,
            stripe_price_id=price_id,
            current_period_start=current_period_start.isoformat() if current_period_start else None,
            current_period_end=current_period_end.isoformat() if current_period_end else None,
            cancel_at=cancel_at.isoformat() if cancel_at else None,
        )

        # Reset monthly workflows for new active subscription
        if our_status == "active":
            from app.database import get_db_session
            from app.db_models import Usage

            with get_db_session() as session:
                usage = session.query(Usage).filter(Usage.user_id == user_id).first()
                if usage:
                    usage.monthly_workflows_used = 0
                    session.commit()

        logger.info(
            "Stripe webhook: subscription created/updated successfully",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "plan": plan,
                "status": our_status,
                "price_id": price_id,
                "operation": "upsert" if is_upsert else "update",
            },
        )
    except Exception as e:
        logger.error(
            "Stripe webhook: error upserting subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_upsert_failed",
            },
        )
        return False

    # Mark event as processed AFTER successful DB commit
    if event_id:
        mark_stripe_event_processed(event_id)
    return True


def _handle_subscription_updated(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Subscription was updated (e.g., plan change, renewal)
    subscription = data
    subscription_id = subscription["id"]
    customer_id = subscription["customer"]

    # Check event ordering - don't process if event is older than current subscription state
    if not _should_process_subscription_event(event, subscription_id):
        logger.info(
            "Stripe webhook: skipping out-of-order event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "reason": "out_of_order_event",
            },
        )
        return True  # Return True to acknowledge receipt, but don't process

    # Find user using multiple strategies
    subscription_metadata = subscription.get("metadata", {})
    user_id, user = _find_user_from_subscription(subscription_id, customer_id, subscription_metadata)

    if not user_id:
        logger.warning(
            "Stripe webhook: user not found for subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "subscription_metadata": subscription_metadata,
                "reason": "user_not_found",
            },
        )
        return False

    # Derive price_id from subscription object
    price_id = None
    if subscription.get("items") and len(subscription["items"]["data"]) > 0:
        price_id = subscription["items"]["data"][0].get("price", {}).get("id")

    # Derive plan from price_id (compare to configured price IDs)
    plan = _get_plan_from_price_id(price_id) if price_id else None

    # Try to get plan from price metadata as fallback
    if price_id:
        price_metadata = get_price_metadata(price_id) or {}
        plan = price_metadata.get("plan", plan)

    # Fallback to subscription metadata or existing user data if still not available
    if not plan:
        metadata = subscription.get("metadata", {})
        plan = metadata.get("plan") or (user.get("subscription_plan") if user else None)

    status = subscription["status"]
    # Keep Stripe semantics: "past_due" is not the same as "canceled".
    # We persist a small set of statuses that the execution gate understands.
    if status in ["active", "trialing"]:
        our_status = "active"
    elif status == "past_due":
        our_status = "past_due"
    elif status in ["canceled", "cancelled"]:
        our_status = "cancelled"
    elif status == "unpaid":
        our_status = "unpaid"
    else:
        # Covers: incomplete, incomplete_expired, paused, etc.
        our_status = status or "expired"

    # Calculate dates (Stripe timestamps are Unix timestamps, convert to UTC datetime)
    # Handle missing dates gracefully (can happen with deleted/cancelled subscriptions)
    current_period_start = None
    current_period_end = None
    if subscription.get("current_period_start"):
        current_period_start = datetime.fromtimestamp(subscription["current_period_start"], tz=timezone.utc)
    if subscription.get("current_period_end"):
        current_period_end = datetime.fromtimestamp(subscription["current_period_end"], tz=timezone.utc)
    # Get cancel_at from Stripe (timestamp when subscription will be canceled)
    # This is the authoritative field - is_subscription_cancelling is derived from this
    cancel_at = None
    cancel_at_timestamp = subscription.get("cancel_at")
    if cancel_at_timestamp:
        cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)

    # Check if this is a new subscription (upsert) or update
    from app.repositories.subscription_repository import get_user_by_stripe_subscription_id

    existing_sub = get_user_by_stripe_subscription_id(subscription_id)
    is_upsert = existing_sub is None

    logger.info(
        "Stripe webhook: processing subscription.updated",
        extra={
            "event_id": event_id,
            "event_type": event_type,
            "subscription_id": subscription_id,
            "customer_id": customer_id,
            "user_id": user_id,
            "status": our_status,
            "plan": plan,
            "price_id": price_id,
            "cancel_at": cancel_at.isoformat() if cancel_at else None,
            "current_period_end": current_period_end.isoformat() if current_period_end else None,
            "operation": "upsert" if is_upsert else "update",
        },
    )

    # Upsert subscription (will create if doesn't exist, update if it does)
    # IMPORTANT: Always pass cancel_at (even if None) to ensure database is updated
    try:
        update_user_subscription(
            user_id=user_id,
            plan=plan,
            status=our_status,
            stripe_subscription_id=subscription_id,
            stripe_customer_id=customer_id,
            stripe_price_id=price_id,
            current_period_start=current_period_start.isoformat() if current_period_start else None,
            current_period_end=current_period_end.isoformat() if current_period_end else None,
            cancel_at=cancel_at.isoformat() if cancel_at else None,
        )
        logger.info(
            "Stripe webhook: subscription updated successfully",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "plan": plan,
                "status": our_status,
                "price_id": price_id,
                "cancel_at": cancel_at.isoformat() if cancel_at else None,
                "operation": "upsert" if is_upsert else "update",
            },
        )
    except Exception as e:
        logger.error(
            "Stripe webhook: error upserting subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_upsert_failed",
            },
        )
        return False

    # Mark event as processed AFTER successful DB commit
    if event_id:
        mark_stripe_event_processed(event_id)
    return True


def _handle_subscription_deleted(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Subscription was cancelled - keep as historical record but downgrade user to free plan
    subscription = data
    subscription_id = subscription["id"]
    customer_id = subscription.get("customer")

    # For deleted subscriptions, we still check ordering using the event timestamp
    # vs the subscription's deleted timestamp (if available) or updated timestamp
    # Note: Deleted subscriptions may not be retrievable, so we check before trying
    try:
        # Try to retrieve subscription to check timestamp (might fail if already deleted)
        current_subscription = stripe.Subscription.retrieve(subscription_id)
        if not _should_process_subscription_event(event, subscription_id):
            logger.info(
                "Stripe webhook: skipping out-of-order deletion event",
                extra={
                    "event_id": event_id,
                    "event_type": event_type,
                    "subscription_id": subscription_id,
                    "customer_id": customer_id,
                    "reason": "out_of_order_event",
                },
            )
            return True
    except stripe.error.StripeError:
        # Subscription already deleted or not found - process the deletion event
        logger.debug(
            "Stripe webhook: subscription not found in Stripe, processing deletion event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "reason": "subscription_already_deleted",
            },
        )

    # Find user using multiple strategies
    subscription_metadata = subscription.get("metadata", {})
    user_id, user = _find_user_from_subscription(subscription_id, customer_id, subscription_metadata)

    if not user_id:
        logger.warning(
            "Stripe webhook: user not found for subscription deletion",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "subscription_metadata": subscription_metadata,
                "reason": "user_not_found",
            },
        )
        return False

    # Keep subscription as historical record with status="cancelled"
    # Access logic will completely ignore cancelled subscriptions - user immediately downgraded to free plan
    # Pass stripe_subscription_id to ensure we update existing subscription, not create new one
    # Set status="cancelled" - this subscription will NEVER grant access regardless of current_period_end
    try:
        update_user_subscription(
            user_id=user_id,
            status="cancelled",
            stripe_subscription_id=subscription_id,
            stripe_customer_id=customer_id
        )
        logger.info(
            "Stripe webhook: subscription cancelled, user downgraded to free plan",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "status": "cancelled",
                "access_revoked": True,
            },
        )
    except Exception as e:
        logger.error(
            "Stripe webhook: error updating cancelled subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_cancellation_failed",
            },
        )
        return False

    # Mark event as processed AFTER successful DB commit
    if event_id:
        mark_stripe_event_processed(event_id)
    return True

