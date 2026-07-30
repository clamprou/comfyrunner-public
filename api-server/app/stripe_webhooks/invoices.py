import stripe
from datetime import datetime, timezone

from app.stripe_cache import get_price_metadata
from app.stripe_service import logger, _get_plan_from_price_id, _find_user_from_subscription
from app.repositories.subscription_repository import update_user_subscription
from app.repositories.stripe_event_repository import mark_stripe_event_processed

from .guards import _should_process_subscription_event


def _handle_invoice_paid(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Recurring payment was successful (or one-time payment)
    invoice = data
    # Subscription ID can be at top level OR nested in parent.subscription_details.subscription
    subscription_id = invoice.get("subscription")
    if not subscription_id:
        # Check nested location for subscription ID (newer Stripe API format)
        parent = invoice.get("parent", {})
        if parent:
            subscription_details = parent.get("subscription_details", {})
            if subscription_details:
                subscription_id = subscription_details.get("subscription")

    # Handle one-time invoices (not subscription-related)
    if not subscription_id:
        # Check if this is a subscription invoice by looking at invoice lines
        # One-time invoices won't have subscription_id, and we should ignore them
        invoice_id = invoice.get("id", "unknown")
        customer_id = invoice.get("customer", "unknown")
        logger.info(
            "Stripe webhook: invoice.paid has no subscription_id (one-time invoice), ignoring",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "invoice_id": invoice_id,
                "customer_id": customer_id,
                "reason": "one_time_invoice",
            },
        )
        # Return True to acknowledge receipt, but don't process (not a subscription invoice)
        if event_id:
            mark_stripe_event_processed(event_id)
        return True

    # Retrieve subscription to get customer_id and details
    customer_id = None
    try:
        subscription = stripe.Subscription.retrieve(subscription_id)
        customer_id = subscription.get("customer")
    except stripe.error.StripeError as e:
        logger.error(
            "Stripe webhook: error retrieving subscription in invoice.paid handler",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": invoice.get("customer"),  # Fallback to invoice customer
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_retrieval_failed",
            },
        )
        return False

    # Check event ordering - don't process if event is older than current subscription state
    if not _should_process_subscription_event(event, subscription_id):
        logger.info(
            "Stripe webhook: skipping out-of-order invoice.paid event",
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
            "Stripe webhook: user not found for invoice.paid",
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

    # Get price_id from subscription
    price_id = None
    if subscription.get("items") and len(subscription["items"]["data"]) > 0:
        price_id = subscription["items"]["data"][0].get("price", {}).get("id")

    # Derive plan from price_id (compare to configured price IDs)
    plan = _get_plan_from_price_id(price_id) if price_id else None

    # Try to get plan from price metadata as fallback
    if price_id:
        price_metadata = get_price_metadata(price_id) or {}
        plan = price_metadata.get("plan", plan)

    # Handle missing dates gracefully - try multiple ways to access dates
    # First try to get dates from invoice lines (most reliable for new subscriptions)
    current_period_end = None
    current_period_start = None
    try:
        # Check invoice lines for period dates (newly created subscriptions)
        lines = invoice.get("lines", {})
        if lines and lines.get("data") and len(lines["data"]) > 0:
            first_line = lines["data"][0]
            period = first_line.get("period", {})
            if period.get("start"):
                current_period_start = datetime.fromtimestamp(period["start"], tz=timezone.utc)
            if period.get("end"):
                current_period_end = datetime.fromtimestamp(period["end"], tz=timezone.utc)
    except (KeyError, TypeError, ValueError) as e:
        logger.debug(f"Could not extract period dates from invoice lines: {e}")

    # If not in invoice lines, try invoice root level
    if not current_period_start or not current_period_end:
        try:
            if invoice.get("period_start"):
                current_period_start = datetime.fromtimestamp(invoice["period_start"], tz=timezone.utc)
            if invoice.get("period_end"):
                current_period_end = datetime.fromtimestamp(invoice["period_end"], tz=timezone.utc)
        except (KeyError, TypeError, ValueError) as e:
            logger.debug(f"Could not extract period dates from invoice root: {e}")

    # If still not found, try subscription object
    if not current_period_start or not current_period_end:
        try:
            # Try attribute access first (Stripe object)
            if hasattr(subscription, 'current_period_start') and subscription.current_period_start:
                if not current_period_start:
                    current_period_start = datetime.fromtimestamp(subscription.current_period_start, tz=timezone.utc)
                if not current_period_end:
                    current_period_end = datetime.fromtimestamp(subscription.current_period_end, tz=timezone.utc)
            # Try dictionary access (dict-like)
            elif subscription.get("current_period_start"):
                if not current_period_start:
                    current_period_start = datetime.fromtimestamp(subscription["current_period_start"], tz=timezone.utc)
                if not current_period_end:
                    current_period_end = datetime.fromtimestamp(subscription["current_period_end"], tz=timezone.utc)
        except (AttributeError, KeyError, TypeError, ValueError) as e:
            logger.warning(f"Could not extract period dates from subscription {subscription_id}: {e}")

    # Get cancel_at from Stripe (timestamp when subscription will be canceled)
    cancel_at = None
    try:
        cancel_at_timestamp = getattr(subscription, 'cancel_at', None) or subscription.get("cancel_at")
        if cancel_at_timestamp:
            cancel_at = datetime.fromtimestamp(cancel_at_timestamp, tz=timezone.utc)
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        logger.warning(f"Could not extract cancel_at from subscription {subscription_id}: {e}")
        
    # Update subscription (renewal) - upsert will create if doesn't exist
    try:
        update_user_subscription(
            user_id=user_id,
            stripe_subscription_id=subscription_id,  # Required for upsert
            plan=plan,  # Derive plan from price_id
            current_period_start=current_period_start.isoformat() if current_period_start else None,
            current_period_end=current_period_end.isoformat() if current_period_end else None,
            cancel_at=cancel_at.isoformat() if cancel_at else None,
            status="active",
            stripe_customer_id=customer_id,
            stripe_price_id=price_id
        )
        # Check if this is a new subscription (upsert) or update
        from app.repositories.subscription_repository import get_user_by_stripe_subscription_id
        existing_sub = get_user_by_stripe_subscription_id(subscription_id)
        is_upsert = existing_sub is None
        
        logger.info(
            "Stripe webhook: subscription renewal processed",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "plan": plan,
                "price_id": price_id,
                "current_period_end": current_period_end.isoformat() if current_period_end else None,
                "operation": "upsert" if is_upsert else "update"
            }
        )
    except Exception as e:
        logger.error(
            "Stripe webhook: error upserting subscription renewal",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_renewal_failed"
            },
            exc_info=True
        )
        return False
    
    # Mark event as processed AFTER successful DB commit
    if event_id:
        mark_stripe_event_processed(event_id)
    return True


def _handle_invoice_payment_failed(event: dict, data: dict, event_id, event_type: str) -> bool:
    # Payment attempt failed - update subscription to past_due
    invoice = data
    # Subscription ID can be at top level OR nested in parent.subscription_details.subscription
    subscription_id = invoice.get("subscription")
    if not subscription_id:
        # Check nested location for subscription ID (newer Stripe API format)
        parent = invoice.get("parent", {})
        if parent:
            subscription_details = parent.get("subscription_details", {})
            if subscription_details:
                subscription_id = subscription_details.get("subscription")

    if not subscription_id:
        logger.warning(
            "Stripe webhook: invoice.payment_failed missing subscription_id",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "customer_id": invoice.get("customer"),
                "reason": "missing_subscription_id"
            }
        )
        return False

    # Check event ordering - don't process if event is older than current subscription state
    if not _should_process_subscription_event(event, subscription_id):
        logger.info(
            "Stripe webhook: skipping out-of-order invoice.payment_failed event",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": invoice.get("customer"),
                "reason": "out_of_order_event",
            },
        )
        return True  # Return True to acknowledge receipt, but don't process

    # Retrieve subscription to get customer_id and status
    try:
        subscription = stripe.Subscription.retrieve(subscription_id)
        customer_id = subscription.get("customer")
        current_status = subscription.status
    except stripe.error.StripeError as e:
        logger.error(
            "Stripe webhook: error retrieving subscription in invoice.payment_failed handler",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": invoice.get("customer"),  # Fallback to invoice customer
                "error": str(e),
                "error_type": type(e).__name__,
                "reason": "subscription_retrieval_failed",
            },
        )
        return False

    # Find user using multiple strategies
    subscription_metadata = subscription.get("metadata", {})
    user_id, user = _find_user_from_subscription(subscription_id, customer_id, subscription_metadata)

    if not user_id:
        logger.warning(
            "Stripe webhook: user not found for invoice.payment_failed",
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

    # Only update to past_due if subscription is still active or past_due
    # If subscription is already canceled, don't change it
    if current_status in ["active", "past_due", "trialing"]:
        # Update subscription status to past_due
        try:
            update_user_subscription(
                user_id=user_id,
                status="past_due"
            )
            logger.warning(
                "Stripe webhook: payment failed, subscription updated to past_due",
                extra={
                    "event_id": event_id,
                    "event_type": event_type,
                    "subscription_id": subscription_id,
                    "customer_id": customer_id,
                    "user_id": user_id,
                    "status": "past_due",
                    "previous_status": current_status,
                },
            )
        except Exception as e:
            logger.error(
                "Stripe webhook: error updating subscription to past_due",
                extra={
                    "event_id": event_id,
                    "event_type": event_type,
                    "subscription_id": subscription_id,
                    "customer_id": customer_id,
                    "user_id": user_id,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "reason": "status_update_failed",
                },
            )
            return False
    else:
        # Subscription already in a terminal state (canceled, unpaid, etc.)
        logger.info(
            "Stripe webhook: payment failed but subscription already in terminal state, skipping update",
            extra={
                "event_id": event_id,
                "event_type": event_type,
                "subscription_id": subscription_id,
                "customer_id": customer_id,
                "user_id": user_id,
                "current_status": current_status,
                "reason": "already_terminal_state",
            },
        )

    # Mark event as processed AFTER successful DB commit (or if no update needed)
    if event_id:
        mark_stripe_event_processed(event_id)
    return True

