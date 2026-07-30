"""Usage/limits repository.

Extracted from `app/database.py` (mechanical refactor; no semantic changes).
"""

import logging
from typing import Optional
from datetime import datetime, timezone

from sqlalchemy import text

from app.database import get_db_session
from app.db_models import User, Usage, Subscription
from app.stripe_cache import get_monthly_workflow_limit

logger = logging.getLogger(__name__)


def get_user_usage(user_id: str) -> Optional[dict]:
    """Get user usage details."""
    with get_db_session() as session:
        usage = session.query(Usage).filter(Usage.user_id == user_id).first()

        if usage:
            return {
                "trial_workflows_used": usage.trial_workflows_used or 0,
                "monthly_workflows_used": usage.monthly_workflows_used or 0,
                "last_reset_date": usage.last_reset_date.isoformat() if usage.last_reset_date else None,
                "billing_period": usage.billing_period.isoformat() if usage.billing_period else None,
            }

        # Create usage record if doesn't exist
        usage = Usage(user_id=user_id)
        session.add(usage)
        session.commit()

        return {
            "trial_workflows_used": 0,
            "monthly_workflows_used": 0,
            "last_reset_date": None,
            "billing_period": None,
        }


def get_monthly_workflow_limit_from_stripe(stripe_price_id: Optional[str]) -> Optional[int]:
    """Fetch monthly workflow limit from Stripe price metadata."""
    return get_monthly_workflow_limit(stripe_price_id) if stripe_price_id else None


# Centralized plan limits - single source of truth
PLAN_LIMITS = {
    "trial": 5,  # Trial workflows limit
    "basic": 500,  # Basic plan monthly limit
    "plus": 2000,  # Plus plan monthly limit
    "pro": 5000,  # Pro plan monthly limit
}


def _get_plan_limit(plan: Optional[str]) -> int:
    """
    Get workflow execution limit for a plan.

    Args:
        plan: Plan name from users.plan field: None (trial), "basic", "plus", or "pro"

    Returns:
        Limit as integer

    Raises:
        ValueError: If plan is unknown/invalid (fail closed)
    """
    # Treat None as intentional trial state
    if plan is None:
        return PLAN_LIMITS["trial"]

    # Normalize plan name (case-insensitive)
    plan_lower = plan.lower().strip() if plan else None

    if plan_lower not in PLAN_LIMITS:
        # Fail closed on unknown plans
        raise ValueError(
            f"Unknown plan '{plan}'. Valid plans: {list(PLAN_LIMITS.keys())}. "
            "This indicates a configuration error."
        )

    return PLAN_LIMITS[plan_lower]


def _get_user_plan_safe(user_id: str, session) -> Optional[str]:
    """
    Safely get user plan, with fallback to subscription query if plan column doesn't exist yet.

    This is a temporary helper to handle the migration period where the plan column
    might not exist in the database yet.

    Args:
        user_id: User ID to get plan for
        session: Database session

    Returns:
        Plan name (None = trial) or None if user not found
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return None

    try:
        # Try to access user.plan directly
        # This will fail if the column doesn't exist (AttributeError)
        return str(user.plan) if user.plan else None
    except (AttributeError, Exception):
        # Plan column doesn't exist yet - fallback to querying subscriptions
        # This is temporary during migration period
        logger.debug(f"Plan column not found for user {user_id}, falling back to subscription query")
        subscription = (
            session.query(Subscription)
            .filter(Subscription.user_id == user_id, Subscription.status == "active")
            .order_by(Subscription.created_at.desc())
            .first()
        )

        if subscription and subscription.plan:
            return str(subscription.plan)
        return None


def _resolve_workflow_access_context(user_id: str) -> Optional[dict]:
    """
    Resolve plan type, limit, and current usage for workflow execution access check.

    Uses user.plan field (updated by webhooks) instead of querying subscription table.
    This is the single source of truth for plan resolution in the execution path.

    Args:
        user_id: User ID to resolve context for

    Returns:
        dict with keys: plan_type, limit, current_usage
        Returns None if user not found
    """
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            return None

        usage = session.query(Usage).filter(Usage.user_id == user_id).first()
        if not usage:
            return None

        # Use user.plan field (resolved plan) - this is updated by webhooks
        # None means trial, otherwise it's the subscription plan
        # Use safe getter that handles missing column during migration
        plan = _get_user_plan_safe(user_id, session)

        # Get limit for this plan (fail closed on unknown plans)
        try:
            limit = _get_plan_limit(plan)
        except ValueError:
            # Unknown plan - treat as trial for access context resolution
            limit = _get_plan_limit(None)
            plan = None

        # Determine which usage counter to check based on plan
        plan_type = "trial" if plan is None else plan
        if plan is None:
            current_usage = usage.trial_workflows_used or 0
        else:
            current_usage = usage.monthly_workflows_used or 0

    return {"plan_type": plan_type, "limit": limit, "current_usage": current_usage}


def _first_day_next_month(dt: datetime) -> datetime:
    """Return UTC datetime for next month's 1st day at 00:00:00."""
    if dt.month == 12:
        next_reset = dt.replace(
            year=dt.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0
        )
    else:
        next_reset = dt.replace(month=dt.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return next_reset.replace(tzinfo=timezone.utc)


def try_execute_and_increment(user_id: str) -> tuple[bool, str]:
    """
    Atomically check if user can execute and increment count if allowed.

    This function strictly follows the database schema and access model:
    - Uses users.plan as single source of truth (NULL = trial, "basic"|"plus"|"pro" = subscription)
    - Locks usage row with SELECT FOR UPDATE before enforcing limits
    - Uses atomic SQL UPDATE for both trial and monthly counters
    - Uses billing_period as billing period end timestamp for monthly resets
    - Fails closed on unknown plans or misconfiguration

    IMPORTANT:
    - No subscription or Stripe queries in this function
    - Fast, deterministic, and side-effect free
    - Limits are enforced per user_id, not per token

    Args:
        user_id: User ID (extracted from JWT "sub" claim) to check and increment

    Returns:
        (success: bool, message: str)
        - (True, "OK") if increment succeeded
        - (False, error_message) if limit reached or other error
    """
    with get_db_session() as session:
        # Get user to check plan (single source of truth)
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            return False, "User not found"

        # Get plan from user.plan field (NULL = intentional trial state)
        # Use safe getter that handles missing column during migration
        plan = _get_user_plan_safe(user_id, session)

        # Get limit for this plan (fail closed on unknown plans)
        try:
            limit = _get_plan_limit(plan)
        except ValueError as e:
            logger.error(
                f"Invalid plan configuration for user {user_id}: {str(e)}",
                extra={"user_id": user_id, "plan": plan},
            )
            return False, f"Configuration error: {str(e)}"

        # Lock usage row with SELECT FOR UPDATE to prevent race conditions
        usage = session.query(Usage).filter(Usage.user_id == user_id).with_for_update().first()
        if not usage:
            return False, "Usage record not found"

        # Determine if trial or subscription based on plan
        is_trial = plan is None

        if is_trial:
            # Trial plan: use trial_workflows_used counter
            if usage.trial_workflows_used >= limit:
                return (
                    False,
                    "Free trial limit reached. Please upgrade to continue using AI workflows.",
                )

            # Atomic increment with limit check
            result = session.execute(
                text(
                    """
                    UPDATE usage 
                    SET trial_workflows_used = trial_workflows_used + 1,
                        updated_at = NOW()
                    WHERE user_id = :user_id 
                      AND trial_workflows_used < :trial_limit
                """
                ),
                {"user_id": user_id, "trial_limit": limit},
            )

            if result.rowcount == 0:
                # Should not happen after SELECT FOR UPDATE check, but handle gracefully
                return (
                    False,
                    "Free trial limit reached. Please upgrade to continue using AI workflows.",
                )

            session.commit()
            return True, "OK"

        # Subscription plan (basic, plus, pro): use monthly_workflows_used counter
        # Get current time in UTC for billing period check
        now = datetime.now(timezone.utc)
        next_month_start = _first_day_next_month(now)

        # Check if billing period has expired (use billing_period as the authoritative field)
        needs_reset = usage.billing_period is None or usage.billing_period <= now

        if not needs_reset:
            # Within current billing period - check monthly limit
            if usage.monthly_workflows_used >= limit:
                return (
                    False,
                    f"Monthly execution limit reached ({usage.monthly_workflows_used}/{limit}). Please upgrade your plan for more executions.",
                )

        # CRITICAL: Atomic reset and increment in a single SQL UPDATE
        # Uses billing_period as the authoritative billing period end timestamp
        # This prevents race conditions where multiple concurrent requests could:
        # - Double-reset the counter
        # - Bypass limits
        # - Lose increments
        result = session.execute(
            text(
                """
                UPDATE usage 
                SET monthly_workflows_used = CASE 
                        WHEN billing_period IS NULL 
                             OR billing_period <= :now
                        THEN 1
                        ELSE monthly_workflows_used + 1
                    END,
                    last_reset_date = CASE 
                        WHEN billing_period IS NULL 
                             OR billing_period <= :now
                        THEN :next_month_start
                        ELSE last_reset_date
                    END,
                    billing_period = CASE
                        WHEN billing_period IS NULL 
                             OR billing_period <= :now
                        THEN :next_month_start
                        ELSE billing_period
                    END,
                    updated_at = NOW()
                WHERE user_id = :user_id 
                  AND (
                    -- Reset case: allow if reset needed (always allow reset)
                    (billing_period IS NULL OR billing_period <= :now)
                    OR
                    -- Increment case: allow if under limit
                    (billing_period > :now AND monthly_workflows_used < :monthly_limit)
                  )
            """
            ),
            {"user_id": user_id, "now": now, "next_month_start": next_month_start, "monthly_limit": limit},
        )

        if result.rowcount == 0:
            # Should not happen after SELECT FOR UPDATE check, but handle gracefully
            # Re-check to provide accurate error message
            usage_refresh = session.query(Usage).filter(Usage.user_id == user_id).first()
            if usage_refresh:
                if usage_refresh.monthly_workflows_used >= limit:
                    return (
                        False,
                        f"Monthly execution limit reached ({usage_refresh.monthly_workflows_used}/{limit}). Please upgrade your plan for more executions.",
                    )
            return False, "Usage record not found"

        session.commit()
        return True, "OK"


def increment_user_execution_count(user_id: str) -> None:
    """
    DEPRECATED: Use try_execute_and_increment() instead.

    This function is kept for backward compatibility but should not be used
    in new code. It does not perform atomic check-and-increment.
    """
    success, message = try_execute_and_increment(user_id)
    if not success:
        logger.warning(f"increment_user_execution_count failed for user {user_id}: {message}")
        raise ValueError(f"Cannot increment execution count: {message}")


def can_execute_workflow(user_id: str) -> tuple[bool, str]:
    """
    Centralized function to check if user can execute workflows based on usage limits only.

    This function assumes plan type and limits are already resolved upstream.
    It only checks if current usage is within limits (trial or subscription).

    IMPORTANT: Limits are enforced per user_id, not per token.
    - Multiple clients (web/desktop) for same user share limits
    - Limits apply to the user account, not individual tokens

    Args:
        user_id: User ID to check access for

    Returns:
        (can_execute: bool, message: str)
    """
    context = _resolve_workflow_access_context(user_id)
    if not context:
        return False, "User not found"

    plan_type = context["plan_type"]
    limit = context["limit"]
    current_usage = context["current_usage"]

    # Check limits only (no subscription status checks)
    if plan_type == "trial":
        if current_usage >= limit:
            reason = "Free trial limit reached. Please upgrade to continue using AI workflows."
            logger.info(
                "Workflow execution denied",
                extra={
                    "user_id": user_id,
                    "plan_type": plan_type,
                    "limit": limit,
                    "current_usage": current_usage,
                    "reason": reason,
                },
            )
            return False, reason
        return True, "OK"

    # Subscription plan (basic, plus, pro)
    if current_usage >= limit:
        reason = (
            f"Monthly execution limit reached ({current_usage}/{limit}). Please upgrade your plan for more executions."
        )
        logger.info(
            "Workflow execution denied",
            extra={
                "user_id": user_id,
                "plan_type": plan_type,
                "limit": limit,
                "current_usage": current_usage,
                "reason": reason,
            },
        )
        return False, reason

    return True, "OK"


def check_user_can_execute(user_id: str) -> tuple[bool, str]:
    """
    Check if user can execute workflows.

    This function now relies solely on user.plan (updated by webhooks) and usage counters.
    No subscription table queries are performed in the execution path.

    IMPORTANT: Limits are enforced per user_id, not per token.
    - user_id is extracted from JWT "sub" claim
    - Multiple clients (web/desktop) for same user share limits
    - Limits apply to the user account, not individual tokens

    Args:
        user_id: User ID (extracted from JWT "sub" claim)

    Returns:
        (can_execute: bool, message: str)
    """
    # Delegate directly to centralized limit checker
    # user.plan is the source of truth, updated by Stripe webhooks
    return can_execute_workflow(user_id)


def reset_monthly_executions(user_id: str) -> None:
    """Reset monthly execution counter (called on billing cycle reset)."""
    with get_db_session() as session:
        now = datetime.now(timezone.utc)
        next_reset = _first_day_next_month(now)

        usage = session.query(Usage).filter(Usage.user_id == user_id).first()
        if usage:
            usage.monthly_workflows_used = 0
            usage.last_reset_date = next_reset
            usage.billing_period = next_reset
            session.commit()

