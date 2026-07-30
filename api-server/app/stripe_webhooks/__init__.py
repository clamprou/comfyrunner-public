"""Stripe webhook handling package.

This is a mechanical split of webhook logic out of `app/stripe_service.py`.
Behavior, Stripe API calls, database updates, logging, and return values are preserved.
"""

import os
import stripe

from app.config import settings
from app.stripe_service import logger

from .context import _extract_webhook_context
from .guards import is_stripe_event_processed
from app.repositories.stripe_event_repository import (
    try_acquire_stripe_event_lock,
    release_stripe_event_lock,
)
from .checkout import _handle_checkout_session_completed
from .subscriptions import (
    _handle_subscription_created,
    _handle_subscription_updated,
    _handle_subscription_deleted,
)
from .invoices import _handle_invoice_paid, _handle_invoice_payment_failed


# Initialize Stripe (same as `app.stripe_service`)
stripe.api_key = settings.stripe_secret_key or os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = settings.stripe_webhook_secret or os.getenv("STRIPE_WEBHOOK_SECRET", "")


def handle_stripe_webhook(payload: bytes, sig_header: str) -> bool:
    """
    Handle Stripe webhook events.
    
    Args:
        payload: Raw webhook payload
        sig_header: Stripe signature header
    
    Returns:
        True if event was handled, False if ignored
    """
    if not STRIPE_WEBHOOK_SECRET:
        # Treat as misconfiguration: better to fail loudly than to silently ignore billing state.
        raise RuntimeError("STRIPE_WEBHOOK_SECRET not configured")
    
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except ValueError as e:
        logger.error(
            "Stripe webhook signature validation failed: invalid payload",
            extra={
                "error": str(e),
                "error_type": "invalid_payload"
            }
        )
        # Let the route map this to a 400.
        raise ValueError("Invalid Stripe webhook payload") from e
    except stripe.error.SignatureVerificationError as e:
        logger.error(
            "Stripe webhook signature validation failed: invalid signature",
            extra={
                "error": str(e),
                "error_type": "invalid_signature"
            }
        )
        # Let the route map this to a 400.
        raise ValueError("Invalid Stripe webhook signature") from e
    
    # Check idempotency - skip if event already processed
    event_id = event.get("id")
    lock_acquired = False
    if event_id:
        if is_stripe_event_processed(event_id):
            context = _extract_webhook_context(event, event.get("data", {}).get("object", {}))
            logger.info(
                "Stripe webhook event skipped: already processed (idempotency)",
                extra={
                    "event_id": event_id,
                    "event_type": context.get("event_type"),
                    "customer_id": context.get("customer_id"),
                    "subscription_id": context.get("subscription_id"),
                    "reason": "idempotency"
                }
            )
            return True  # Return True to acknowledge receipt to Stripe
        lock_acquired = try_acquire_stripe_event_lock(event_id)
        if not lock_acquired:
            context = _extract_webhook_context(event, event.get("data", {}).get("object", {}))
            logger.info(
                "Stripe webhook event skipped: lock held by another worker",
                extra={
                    "event_id": event_id,
                    "event_type": context.get("event_type"),
                    "customer_id": context.get("customer_id"),
                    "subscription_id": context.get("subscription_id"),
                    "reason": "concurrent_processing",
                },
            )
            return True
        if is_stripe_event_processed(event_id):
            context = _extract_webhook_context(event, event.get("data", {}).get("object", {}))
            logger.info(
                "Stripe webhook event skipped after lock: already processed",
                extra={
                    "event_id": event_id,
                    "event_type": context.get("event_type"),
                    "customer_id": context.get("customer_id"),
                    "subscription_id": context.get("subscription_id"),
                    "reason": "idempotency",
                },
            )
            release_stripe_event_lock(event_id)
            return True
    
    # Handle the event
    event_type = event["type"]
    data = event["data"]["object"]
    context = _extract_webhook_context(event, data)
    
    logger.info(
        "Stripe webhook event received",
        extra={
            "event_id": event_id,
            "event_type": event_type,
            "customer_id": context.get("customer_id"),
            "subscription_id": context.get("subscription_id")
        }
    )

    handlers = {
        "checkout.session.completed": _handle_checkout_session_completed,
        "customer.subscription.created": _handle_subscription_created,
        "customer.subscription.updated": _handle_subscription_updated,
        "customer.subscription.deleted": _handle_subscription_deleted,
        "invoice.paid": _handle_invoice_paid,
        "invoice.payment_failed": _handle_invoice_payment_failed,
    }

    handler = handlers.get(event_type)
    if handler:
        try:
            return handler(event, data, event_id, event_type)
        finally:
            if event_id and lock_acquired:
                release_stripe_event_lock(event_id)
    
    # Event not handled
    logger.warning(
        "Stripe webhook: unhandled event type",
        extra={
            "event_id": event_id,
            "event_type": event_type,
            "customer_id": context.get("customer_id"),
            "subscription_id": context.get("subscription_id"),
            "reason": "unhandled_event_type"
        }
    )
    if event_id and lock_acquired:
        release_stripe_event_lock(event_id)
    return False

