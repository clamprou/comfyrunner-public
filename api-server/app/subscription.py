"""Subscription middleware and utilities.

IMPORTANT: Limits are enforced per user_id, not per token.
- user_id is extracted from JWT "sub" claim via get_current_user()
- All subscription/usage checks use user_id, not token
- Multiple clients (web/desktop) for the same user share limits
- Limits apply to the user account, not individual tokens
"""
from fastapi import Depends, HTTPException, status
from typing import Optional
from datetime import datetime, timezone, timedelta
import os

from app.auth import get_current_user
from app.repositories.subscription_repository import get_user_subscription
from app.repositories.usage_repository import (
    check_user_can_execute,
    get_user_usage,
    get_monthly_workflow_limit_from_stripe,
    can_execute_workflow,
)

# Grace period configuration (in days)
# Default: 3 days grace period for past_due subscriptions
STRIPE_GRACE_PERIOD_DAYS = int(os.getenv("STRIPE_GRACE_PERIOD_DAYS", "7"))


def _subscription_grants_access(subscription) -> tuple[bool, Optional[str]]:
    """
    Check if a subscription grants access, considering grace period for past_due status.
    
    Access is granted when:
    - Status is "active" (and current_period_end hasn't passed, if set)
    - Status is "past_due" AND current time is within grace period after current_period_end
    
    Access is denied when:
    - Status is "unpaid"
    - Status is "canceled" or "cancelled"
    - Status is "past_due" and grace period has expired
    - Status is "active" but current_period_end has passed (no grace for active)
    
    Args:
        subscription: Subscription object to check
        
    Returns:
        (grants_access: bool, reason: Optional[str])
        - (True, None) if access is granted
        - (False, reason_string) if access is denied
    """
    if not subscription:
        return False, "No subscription found"
    
    status = subscription.status
    now = datetime.now(timezone.utc)
    
    # Safety check: explicitly skip cancelled/unpaid subscriptions
    # Use case-insensitive check and strip whitespace
    status_lower = (status or "").lower().strip()
    if status_lower in ("unpaid", "canceled", "cancelled"):
        # Don't return an error - just skip (caller should have filtered these out)
        # But if we get here, return False without storing reason
        return False, None
    
    # Active subscriptions grant access (if period hasn't expired)
    if status == "active":
        if subscription.current_period_end:
            if subscription.current_period_end >= now:
                return True, None
            else:
                # Period has expired - no grace for active subscriptions
                return False, "Subscription period has expired. Please renew your subscription."
        else:
            # No end date but status is active - treat as active
            return True, None
    
    # Past due subscriptions: check grace period
    if status == "past_due":
        if not subscription.current_period_end:
            # No period end date - deny access
            return False, "Subscription is past due. Please update your payment method."
        
        # Calculate grace period end
        grace_period_end = subscription.current_period_end + timedelta(days=STRIPE_GRACE_PERIOD_DAYS)
        
        if now <= grace_period_end:
            # Within grace period - grant access
            return True, None
        else:
            # Grace period expired - deny access
            days_expired = (now - grace_period_end).days
            return False, f"Subscription payment is past due and grace period has expired ({days_expired} day(s) ago). Please update your payment method to restore access."
    
    # Unknown status - deny access
    return False, f"Subscription status '{status}' does not grant access. Please contact support."


def check_subscription_required(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Dependency to check if user has valid subscription for AI API calls.
    
    Extracts user_id from current_user (obtained from JWT "sub" claim)
    and checks subscription/usage limits per user_id.
    
    Raises HTTPException if subscription check fails.
    
    Note:
        - Limits are enforced per user_id, not per token
        - Multiple clients (web/desktop) for same user share limits
    """
    # Extract user_id from JWT (stored in current_user["id"])
    user_id = current_user["id"]
    can_execute, message = check_user_can_execute(user_id)
    
    if not can_execute:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=message
        )
    
    return current_user


def can_user_execute_workflow(user_id: str) -> tuple[bool, str]:
    """
    Check if user can execute workflows.
    
    Returns:
        (can_execute: bool, message: str)
    """
    return check_user_can_execute(user_id)


def get_subscription_status(user_id: str) -> dict:
    """
    Get current subscription status for user.
    
    Optimized version that combines database queries and uses fallback limits
    immediately to avoid blocking on Stripe API calls.
    
    Returns:
        dict with subscription information
    """
    from app.database import get_db_session
    from app.db_models import User, Subscription, Usage
    from datetime import datetime, timezone
    
    # Single database query with JOINs to get all data at once
    with get_db_session() as session:
        # Query user, subscription, and usage in one go
        # For subscription: get subscriptions that can grant access (active or past_due with grace period)
        # We'll filter by status in the join, but need to check all subscriptions to find the one that grants access
        from sqlalchemy import and_, or_
        result = session.query(User, Subscription, Usage).outerjoin(
            Subscription, 
            and_(
                User.id == Subscription.user_id,
                or_(
                    Subscription.status == "active",  # Active subscriptions
                    Subscription.status == "past_due"  # Past due subscriptions (may grant access during grace period)
                )
            )
        ).outerjoin(
            Usage, User.id == Usage.user_id
        ).filter(User.id == user_id).order_by(Subscription.created_at.desc()).first()
        
        if not result:
            return {
                "subscription_plan": None,
                "subscription_status": None,
                "trial_workflows_used": 0,
                "monthly_workflows_used": 0,
                "can_execute": False,
                "message": "User not found"
            }
        
        user, subscription, usage = result
        
        # Log which subscription was selected (if any)
        import logging
        logger = logging.getLogger(__name__)
        if subscription:
            logger.info(
                f"Selected subscription for user {user_id} in get_subscription_status: "
                f"stripe_subscription_id={subscription.stripe_subscription_id}, "
                f"plan={subscription.plan}, "
                f"status={subscription.status}, "
                f"created_at={subscription.created_at.isoformat() if subscription.created_at else None}"
            )
        else:
            logger.debug(f"No active subscription found for user {user_id} in get_subscription_status")
        
        # Create usage record if it doesn't exist
        if not usage:
            usage = Usage(user_id=user_id)
            session.add(usage)
            session.commit()
            # Re-query to get the created usage record
            usage = session.query(Usage).filter(Usage.user_id == user_id).first()
        
        # Extract usage data
        trial_used = usage.trial_workflows_used or 0
        monthly_used = usage.monthly_workflows_used or 0
        last_reset_date = usage.last_reset_date.isoformat() if usage.last_reset_date else None
        
        # Check if subscription grants access (considering grace period for past_due)
        # Note: Query already filters for active/past_due only, but double-check to skip cancelled
        has_active_subscription = False
        active_subscription = None
        access_denied_reason = None
        
        if subscription:
            # Skip cancelled/unpaid subscriptions - they should never grant access
            if subscription.status not in ("unpaid", "canceled", "cancelled"):
                grants_access, reason = _subscription_grants_access(subscription)
                if grants_access:
                    has_active_subscription = True
                    active_subscription = subscription
                else:
                    access_denied_reason = reason
        
        # If subscription doesn't grant access due to status, return error immediately
        if not has_active_subscription and access_denied_reason:
            return {
                "subscription_plan": subscription.plan if subscription else None,
                "subscription_status": subscription.status if subscription else None,
                "trial_workflows_used": trial_used,
                "monthly_workflows_used": 0,
                "current_period_start": subscription.current_period_start.isoformat() if subscription and subscription.current_period_start else None,
                "current_period_end": subscription.current_period_end.isoformat() if subscription and subscription.current_period_end else None,
                "last_reset_date": last_reset_date,
                "can_execute": False,
                "message": access_denied_reason,
                "usage": {
                    "type": "trial",
                    "used": trial_used,
                    "limit": 5,
                    "remaining": max(0, 5 - trial_used)
                }
            }
        
        # If no active subscription, user is on trial (even if they have a cancelled subscription record)
        if not has_active_subscription:
            can_execute = trial_used < 5
            message = "OK" if can_execute else "Free trial limit reached. Please upgrade to continue using AI workflows."
            
            usage_info = {
                "type": "trial",
                "used": trial_used,
                "limit": 5,
                "remaining": max(0, 5 - trial_used)
            }
            
            return {
                "subscription_plan": None,
                "subscription_status": None,
                "trial_workflows_used": trial_used,
                "monthly_workflows_used": 0,
                "current_period_start": None,
                "current_period_end": None,
                "last_reset_date": last_reset_date,
                "can_execute": can_execute,
                "message": message,
                "usage": usage_info
            }
        
        # Paid subscription - extract subscription data from active subscription
        subscription_plan = active_subscription.plan
        subscription_status = active_subscription.status
        # Derive "canceling at period end" from cancel_at + status
        # If status is 'active' and cancel_at is not NULL, subscription is canceling at period end
        cancel_at = active_subscription.cancel_at.isoformat() if active_subscription.cancel_at else None
        is_subscription_cancelling = subscription_status == "active" and cancel_at is not None
        stripe_price_id = active_subscription.stripe_price_id
        current_period_start = active_subscription.current_period_start.isoformat() if active_subscription.current_period_start else None
        current_period_end = active_subscription.current_period_end.isoformat() if active_subscription.current_period_end else None
        
        # Use fallback limits immediately (don't wait for Stripe API)
        # Stripe metadata fetch is async/cached and will update on next request if needed
        if subscription_plan == "basic":
            monthly_limit = 500
        elif subscription_plan == "plus":
            monthly_limit = 2000
        elif subscription_plan == "pro":
            monthly_limit = 5000
        else:
            monthly_limit = 0
        
        # Try to get from Stripe cache (non-blocking, uses cached value if available)
        # This won't block if cache miss - just uses fallback
        try:
            cached_limit = get_monthly_workflow_limit_from_stripe(stripe_price_id)
            if cached_limit is not None:
                monthly_limit = cached_limit
        except Exception:
            # Silently fall back to default - don't log warning on every request
            pass
        
        # Check if user can execute using centralized access checker
        # This function assumes subscription status is already validated and only checks limits
        can_execute, message = can_execute_workflow(user_id)
        
        usage_info = {
            "type": "monthly",
            "used": monthly_used,
            "limit": monthly_limit,
            "remaining": max(0, monthly_limit - monthly_used)
        }
        
        return {
            "subscription_plan": subscription_plan,
            "subscription_status": subscription_status,
            "is_subscription_cancelling": is_subscription_cancelling,  # True if subscription is active and has cancel_at set
            "cancel_at": cancel_at,  # Actual cancel timestamp from Stripe
            "trial_workflows_used": trial_used,
            "monthly_workflows_used": monthly_used,
            "current_period_start": current_period_start,
            "current_period_end": current_period_end,
            "last_reset_date": last_reset_date,
            "can_execute": can_execute,
            "message": message,
            "usage": usage_info
        }

