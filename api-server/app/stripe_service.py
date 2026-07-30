"""Stripe integration for subscription management."""
import os
import logging
from typing import Optional, Tuple, Dict
import stripe
from app.config import settings
from app.stripe_cache import get_price_metadata
from app.repositories.subscription_repository import (
    update_user_subscription,
    get_user_by_stripe_subscription_id,
    get_user_by_stripe_customer_id,
)
from app.repositories.user_repository import get_user_by_id
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

# Initialize Stripe
stripe.api_key = settings.stripe_secret_key or os.getenv("STRIPE_SECRET_KEY", "")

# Plan price IDs - these should be set in environment variables or config
STRIPE_BASIC_PRICE_ID = settings.stripe_basic_price_id or os.getenv("STRIPE_BASIC_PRICE_ID", "")
STRIPE_PLUS_PRICE_ID = settings.stripe_plus_price_id or os.getenv("STRIPE_PLUS_PRICE_ID", "")
STRIPE_PRO_PRICE_ID = settings.stripe_pro_price_id or os.getenv("STRIPE_PRO_PRICE_ID", "")


# Plan tier order for upgrade/downgrade detection (higher = more expensive)
_PLAN_ORDER = {"basic": 1, "plus": 2, "pro": 3}


def _get_plan_from_price_id(price_id: str) -> Optional[str]:
    """Derive plan name from price_id by comparing to configured price IDs."""
    if not price_id:
        return None
    if price_id == STRIPE_BASIC_PRICE_ID:
        return "basic"
    elif price_id == STRIPE_PLUS_PRICE_ID:
        return "plus"
    elif price_id == STRIPE_PRO_PRICE_ID:
        return "pro"
    return None


def _is_upgrade(current_plan: Optional[str], new_plan: str) -> bool:
    """True if new_plan is a higher tier than current_plan."""
    if not current_plan:
        return True
    return _PLAN_ORDER.get(new_plan, 0) > _PLAN_ORDER.get(current_plan, 0)


def create_checkout_session(user_id: str, user_email: str, plan: str, client_type: str = "desktop") -> Tuple[str, str]:
    """
    Create a Stripe checkout session for subscription, or modify existing subscription.
    
    If user has an existing subscription, modifies it with proration instead of creating new.
    If user has no subscription, creates a new checkout session.
    
    Args:
        user_id: User ID
        user_email: User email
        plan: Subscription plan ('basic', 'plus', or 'pro')
        client_type: Client type ('web' or 'desktop') - determines redirect URL after payment
    
    Returns:
        (checkout_url, session_id)
        For new subscriptions: (checkout_url, session_id)
        For existing subscriptions: ("modified", subscription_id) - frontend should handle this
    """
    if not stripe.api_key:
        raise ValueError("STRIPE_SECRET_KEY not configured")
    
    if plan == "basic":
        price_id = STRIPE_BASIC_PRICE_ID
    elif plan == "plus":
        price_id = STRIPE_PLUS_PRICE_ID
    elif plan == "pro":
        price_id = STRIPE_PRO_PRICE_ID
    else:
        raise ValueError(f"Invalid plan: {plan}")
    
    if not price_id:
        raise ValueError(f"Stripe price ID not configured for plan: {plan}")
    
    # Check if user has existing ACTIVE subscription (only active or trialing)
    # Canceled subscriptions are ignored - they are kept for history but never modified
    from app.repositories.subscription_repository import get_active_user_subscription
    existing_subscription = get_active_user_subscription(user_id)
    
    if existing_subscription and existing_subscription.get("stripe_subscription_id"):
        # User has active subscription - modify it instead of creating new
        stripe_subscription_id = existing_subscription["stripe_subscription_id"]
        current_price_id = existing_subscription.get("stripe_price_id")
        subscription_status = existing_subscription.get("subscription_status")
        
        # Verify subscription is still active in Stripe (safety check)
        try:
            stripe_subscription = stripe.Subscription.retrieve(stripe_subscription_id)
            if stripe_subscription.status not in ["active", "trialing"]:
                # Subscription is no longer active in Stripe, create new checkout
                logger.warning(f"Subscription {stripe_subscription_id} is not active in Stripe (status: {stripe_subscription.status}), creating new checkout")
                existing_subscription = None
            else:
                # Check if they're trying to change to the same plan
                if current_price_id == price_id:
                    raise ValueError(f"User is already on the {plan} plan")
                
                # Get the subscription item ID (needed for modification)
                if not stripe_subscription.get("items") or len(stripe_subscription["items"]["data"]) == 0:
                    raise ValueError("Subscription has no items")
                
                subscription_item_id = stripe_subscription["items"]["data"][0].id
                current_plan = _get_plan_from_price_id(current_price_id) or existing_subscription.get("subscription_plan")
                is_upgrade = _is_upgrade(current_plan, plan)

                # Modify subscription with proration (adds proration to pending invoice)
                modified_subscription = stripe.Subscription.modify(
                    stripe_subscription_id,
                    items=[{
                        "id": subscription_item_id,
                        "price": price_id,
                    }],
                    proration_behavior="create_prorations",
                    billing_cycle_anchor="unchanged",
                    metadata={
                        "user_id": user_id
                    }
                )

                if is_upgrade:
                    # Upgrades: charge proration immediately; only grant new plan after successful payment.
                    try:
                        # Create invoice for subscription; Stripe requires customer; pending proration items are included
                        customer_id = modified_subscription.get("customer")
                        if not customer_id:
                            raise ValueError("Subscription has no customer")
                        inv = stripe.Invoice.create(
                            customer=customer_id,
                            subscription=stripe_subscription_id,
                        )
                        stripe.Invoice.finalize_invoice(inv.id)
                        stripe.Invoice.pay(inv.id)
                    except stripe.error.StripeError as pay_err:
                        # Revert subscription to previous plan
                        try:
                            stripe.Subscription.modify(
                                stripe_subscription_id,
                                items=[{
                                    "id": subscription_item_id,
                                    "price": current_price_id,
                                }],
                                proration_behavior="create_prorations",
                                billing_cycle_anchor="unchanged",
                                metadata={"user_id": user_id},
                            )
                        except stripe.error.StripeError as revert_err:
                            logger.error(
                                f"Failed to revert subscription {stripe_subscription_id} after payment failure: {revert_err}"
                            )
                        msg = getattr(pay_err, "user_message", None) or str(pay_err)
                        raise Exception(f"Upgrade payment failed: {msg}")
                    # Payment succeeded; update DB so user gets new plan access
                    update_user_subscription(
                        user_id=user_id,
                        plan=plan,
                        stripe_price_id=price_id,
                        status="active",
                    )
                    logger.info(
                        f"Upgrade complete: subscription {stripe_subscription_id} for user {user_id} to plan {plan}, proration charged immediately"
                    )
                else:
                    # Downgrade: proration credit on next invoice; grant new plan immediately
                    update_user_subscription(
                        user_id=user_id,
                        plan=plan,
                        stripe_price_id=price_id,
                        status="active",
                    )
                    logger.info(
                        f"Modified subscription {stripe_subscription_id} for user {user_id} to plan {plan} with proration (downgrade)"
                    )

                return "modified", stripe_subscription_id

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error modifying subscription: {e}")
            raise Exception(f"Failed to modify subscription: {str(e)}")
    
    # No active subscription exists - create new checkout session
    # (Canceled subscriptions are ignored and don't block checkout)
    
    # No active subscription exists - create new checkout session
    # Get app base URL for success/cancel URLs based on client type
    if client_type == "web":
        # Use web app URL if configured, otherwise fallback to desktop app URL
        web_app_url = getattr(settings, "web_app_url", None)
        if web_app_url:
            app_base_url = web_app_url
        else:
            # Fallback to desktop app URL if web_app_url not configured
            logger.warning(f"WEB_APP_URL not configured, using desktop app URL for web client checkout. Please set WEB_APP_URL environment variable.")
            app_base_url = getattr(settings, "app_base_url", "http://localhost:5173")
    else:
        # Desktop app - use desktop app URL
        app_base_url = getattr(settings, "app_base_url", "http://localhost:5173")
    
    try:
        session = stripe.checkout.Session.create(
            customer_email=user_email,
            payment_method_types=["card"],
            line_items=[{
                "price": price_id,
                "quantity": 1,
            }],
            mode="subscription",
            success_url=f"{app_base_url}/profile?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{app_base_url}/profile?cancelled=true",
            metadata={
                "user_id": user_id
            },
            subscription_data={
                "metadata": {
                    "user_id": user_id
                }
            }
        )
        
        return session.url, session.id
        
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error creating checkout session: {e}")
        raise Exception(f"Failed to create checkout session: {str(e)}")


def create_customer_portal_session(user_id: str, customer_id: str, return_url: str) -> str:
    """
    Create a Stripe Customer Portal session for the user.
    
    Args:
        user_id: User ID
        customer_id: Stripe customer ID
        return_url: URL to redirect to after the customer portal session
    
    Returns:
        Customer portal session URL
    """
    if not stripe.api_key:
        raise ValueError("STRIPE_SECRET_KEY not configured")
    
    if not customer_id:
        raise ValueError("Customer ID is required to create portal session")
    
    try:
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url
        )
        
        logger.info(f"Created customer portal session for user {user_id}, customer {customer_id}")
        return session.url
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error creating customer portal session: {e}")
        raise Exception(f"Failed to create customer portal session: {str(e)}")


def _find_user_from_subscription(subscription_id: str, customer_id: str, subscription_metadata: dict) -> Tuple[Optional[str], Optional[dict]]:
    """
    Find user_id from subscription using multiple strategies.
    
    Primary strategy: Lookup by stripe_customer_id (stored on subscription records).
    This is the most reliable method as customer_id is consistent across all subscriptions
    for a given user.
    
    Fallback strategy: Get from subscription metadata (user_id).
    This is only used if no user is found via customer_id, typically for subscriptions
    created manually in Stripe Dashboard without proper customer linking.
    
    Returns:
        (user_id, user_dict) or (None, None) if not found
    """
    # Primary strategy: Lookup by customer_id (stored on subscription records)
    # This is the most reliable method as customer_id is consistent across subscriptions
    if customer_id:
        user = get_user_by_stripe_customer_id(customer_id)
        if user:
            return user["id"], user
    
    # Fallback strategy: Get from subscription metadata
    # Only used if no user found via customer_id (e.g., manually created subscriptions)
    user_id = subscription_metadata.get("user_id")
    if user_id:
        user = get_user_by_id(user_id)
        if user:
            return user_id, user
    
    # Note: We don't use subscription_id lookup as primary strategy because:
    # - For new subscriptions, the subscription may not exist in DB yet
    # - customer_id is more reliable as it's consistent across all subscriptions for a user
    # However, we can still try it as a last resort if needed
    user = get_user_by_stripe_subscription_id(subscription_id)
    if user:
        return user["id"], user
    
    return None, None

