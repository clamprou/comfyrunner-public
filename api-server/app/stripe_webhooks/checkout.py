import stripe
from datetime import datetime, timezone

from app.stripe_cache import get_price_metadata
from app.stripe_service import logger, _get_plan_from_price_id
from app.repositories.subscription_repository import update_user_subscription
from app.repositories.stripe_event_repository import mark_stripe_event_processed


def _handle_checkout_session_completed(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Subscription was created
    session = data
    metadata = session.get("metadata", {})
    user_id = metadata.get("user_id")
    subscription_id = session.get("subscription")

    if not user_id or not subscription_id:
        logger.warning(
            "Stripe webhook: checkout.session.completed missing required fields",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "customer_id": None,  # Not yet retrieved
                "subscription_id": subscription_id,
                "user_id": user_id,
                "missing_fields": [f for f in ["user_id", "subscription_id"] if not locals().get(f)],
                "reason": "missing_required_fields",
            },
        )
        return False

    # Get subscription details
    try:
        subscription = stripe.Subscription.retrieve(subscription_id)
        customer_id = subscription.customer
    except Exception as e:
        logger.error(
            "Stripe webhook: error retrieving subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_retrieval_failed",
            },
        )
        return False

    # Derive price_id from subscription object
    price_id = None
    if subscription.get("items") and len(subscription["items"]["data"]) > 0:
        price_id = subscription["items"]["data"][0].get("price", {}).get("id")

    # Derive plan from price_id (compare to configured price IDs)
    plan_from_price_id = _get_plan_from_price_id(price_id) if price_id else None

    # Try to get plan from price metadata as fallback
    plan_from_metadata = plan_from_price_id
    if price_id:
        price_metadata = get_price_metadata(price_id) or {}
        plan_from_metadata = price_metadata.get("plan", plan_from_price_id)

    # Calculate dates (optional metadata - don't block update if unavailable)
    current_period_start = None
    current_period_end = None
    cancel_at = None

    # Try to access current_period_start/end - dates are in items.data[0] for flexible billing
    try:
        # First try root level (for standard subscriptions)
        if hasattr(subscription, "current_period_start") and subscription.current_period_start:
            current_period_start = datetime.fromtimestamp(subscription.current_period_start, tz=timezone.utc)
            current_period_end = datetime.fromtimestamp(subscription.current_period_end, tz=timezone.utc)
            # Get cancel_at from Stripe (timestamp when subscription will be canceled)
            cancel_at_timestamp = getattr(subscription, "cancel_at", None)
            if cancel_at_timestamp:
                cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)
        # Try dictionary access at root level
        elif subscription.get("current_period_start") if hasattr(subscription, "get") else None:
            current_period_start = datetime.fromtimestamp(subscription["current_period_start"], tz=timezone.utc)
            current_period_end = datetime.fromtimestamp(subscription["current_period_end"], tz=timezone.utc)
            # Get cancel_at from Stripe (timestamp when subscription will be canceled)
            cancel_at_timestamp = subscription.get("cancel_at") if hasattr(subscription, "get") else None
            if cancel_at_timestamp:
                cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)
        # Fallback: get from items.data[0] (for flexible billing subscriptions)
        else:
            items = subscription.get("items") if hasattr(subscription, "get") else getattr(subscription, "items", None)
            if items:
                items_data = (
                    items.get("data")
                    if hasattr(items, "get")
                    else (items.data if hasattr(items, "data") else None)
                )
                if items_data and len(items_data) > 0:
                    first_item = items_data[0]
                    # Get period dates from subscription item
                    item_period_start = (
                        first_item.get("current_period_start")
                        if hasattr(first_item, "get")
                        else getattr(first_item, "current_period_start", None)
                    )
                    item_period_end = (
                        first_item.get("current_period_end")
                        if hasattr(first_item, "get")
                        else getattr(first_item, "current_period_end", None)
                    )

                    if item_period_start and item_period_end:
                        current_period_start = datetime.fromtimestamp(item_period_start, tz=timezone.utc)
                        current_period_end = datetime.fromtimestamp(item_period_end, tz=timezone.utc)
                        # Get cancel_at from Stripe (timestamp when subscription will be canceled)
                        cancel_at_timestamp = (
                            subscription.get("cancel_at")
                            if hasattr(subscription, "get")
                            else getattr(subscription, "cancel_at", None)
                        )
                        if cancel_at_timestamp:
                            cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)
                    else:
                        raise ValueError("Period dates not found in subscription items")
                else:
                    raise ValueError("No subscription items found")
            else:
                raise ValueError("Subscription items not accessible")
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        logger.warning(
            "Stripe webhook: could not retrieve subscription dates, continuing without dates",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "date_extraction_failed",
            },
        )

    # Update user subscription with metadata from Stripe
    # Dates are optional - never block update if dates are unavailable
    try:
        # Check if this is a new subscription or an existing one being updated
        # Only check for active subscriptions (canceled ones are ignored)
        from app.repositories.subscription_repository import get_active_user_subscription

        existing_subscription = get_active_user_subscription(user_id)

        # If user already has this subscription ID, it's an update (plan change via modify)
        # If user has a different subscription ID, it's a new subscription (shouldn't happen with modify, but handle it)
        is_new_subscription = (
            not existing_subscription or existing_subscription.get("stripe_subscription_id") != subscription_id
        )

        update_user_subscription(
            user_id=user_id,
            plan=plan_from_metadata,
            status="active",
            stripe_subscription_id=subscription_id,
            stripe_customer_id=customer_id,
            stripe_price_id=price_id,
            current_period_start=current_period_start.isoformat() if current_period_start else None,
            current_period_end=current_period_end.isoformat() if current_period_end else None,
            cancel_at=cancel_at.isoformat() if cancel_at else None,
        )

        if is_new_subscription:
            logger.info(
                "Stripe webhook: created new subscription (upsert)",
                extra={
                    "event_id": event_id,
                    "event_type": event_type,
                    "subscription_id": subscription_id,
                    "customer_id": customer_id,
                    "user_id": user_id,
                    "plan": plan_from_metadata,
                    "price_id": price_id,
                    "operation": "create",
                },
            )
            # Reset monthly workflows for new subscription (not for plan changes)
            from app.database import get_db_session
            from app.db_models import Usage

            with get_db_session() as session:
                usage = session.query(Usage).filter(Usage.user_id == user_id).first()
                if usage:
                    usage.monthly_workflows_used = 0
                    session.commit()
        else:
            logger.info(
                "Stripe webhook: updated existing subscription",
                extra={
                    "event_id": event_id,
                    "event_type": event_type,
                    "subscription_id": subscription_id,
                    "customer_id": customer_id,
                    "user_id": user_id,
                    "plan": plan_from_metadata,
                    "price_id": price_id,
                    "operation": "update",
                },
            )
            # For plan changes, keep usage count (proration handles billing)
    except Exception as e:
        logger.error(
            "Stripe webhook: error updating subscription",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_update_failed",
            },
            exc_info=True,
        )
        return False

    # Mark event as processed AFTER successful DB commit
    if event_id:
        mark_stripe_event_processed(event_id)
    return True

