"""Stripe SDK client wrapper.

Wraps Stripe SDK calls to keep repositories side-effect free.
"""

from __future__ import annotations


class StripeCancellationError(Exception):
    """Raised when Stripe subscription cancellation fails with a StripeError."""


def is_configured() -> bool:
    """Return True if Stripe SDK has an API key configured."""
    import stripe

    return bool(getattr(stripe, "api_key", None))


def cancel_subscription(stripe_subscription_id: str) -> None:
    """Cancel a subscription immediately in Stripe."""
    import stripe

    try:
        stripe.Subscription.delete(stripe_subscription_id)
    except stripe.error.StripeError as e:
        raise StripeCancellationError(str(e)) from e

