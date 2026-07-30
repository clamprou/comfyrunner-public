"""Subscription management routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Request, Body
from app.auth import get_current_user
from app.repositories.usage_repository import try_execute_and_increment, check_user_can_execute
from app.subscription import get_subscription_status
from app.stripe_service import create_checkout_session
from app.stripe_webhooks import handle_stripe_webhook
from app.config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/subscription", tags=["subscription"])


@router.get("/status")
async def get_status(current_user: dict = Depends(get_current_user)):
    """Get current subscription status for the authenticated user."""
    user_id = current_user["id"]
    return get_subscription_status(user_id)


@router.post("/check-execution")
async def check_execution(current_user: dict = Depends(get_current_user)):
    """
    Check if user can execute a workflow.
    Called before workflow execution.
    
    Returns:
        { "can_execute": bool, "message": str }
    """
    user_id = current_user["id"]
    can_execute, message = check_user_can_execute(user_id)
    
    return {
        "can_execute": can_execute,
        "message": message
    }


@router.post("/increment-execution")
async def increment_execution(current_user: dict = Depends(get_current_user)):
    """
    Atomically check limit and increment execution count for user.
    Called after successful workflow execution.
    
    This endpoint uses atomic check-and-increment to prevent race conditions.
    
    Returns:
        { "success": bool, "message": str, "subscription_status": dict }
    """
    user_id = current_user["id"]
    
    # Atomically check limit and increment
    success, message = try_execute_and_increment(user_id)
    
    if not success:
        return {
            "success": False,
            "message": message
        }
    
    # Get updated status
    status_info = get_subscription_status(user_id)
    
    return {
        "success": True,
        "message": "Execution count incremented",
        "subscription_status": status_info
    }


@router.post("/create-checkout")
async def create_checkout(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Create Stripe checkout session for subscription, or modify existing subscription.
    
    If user has an existing subscription, it will be modified with proration instead of creating new.
    If user has no subscription, creates a new checkout session.
    
    Request body: { "plan": "basic" | "plus" | "pro", "client_type": "web" | "desktop" (optional) }
    
    Returns:
        For new subscriptions: { "checkout_url": str, "session_id": str, "modified": false }
        For existing subscriptions: { "modified": true, "subscription_id": str, "message": str }
    """
    body = await request.json()
    plan = body.get("plan")
    client_type = body.get("client_type", "desktop")  # Default to desktop if not provided
    
    if plan not in ["basic", "plus", "pro"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid plan. Must be 'basic', 'plus', or 'pro'"
        )
    
    if client_type not in ["web", "desktop"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid client_type. Must be 'web' or 'desktop'"
        )
    
    user_id = current_user["id"]
    user_email = current_user["email"]
    
    try:
        checkout_url, session_id = create_checkout_session(
            user_id=user_id,
            user_email=user_email,
            plan=plan,
            client_type=client_type
        )
        
        # Check if subscription was modified (not new checkout)
        if checkout_url == "modified":
            return {
                "modified": True,
                "subscription_id": session_id,
                "message": "Subscription plan updated successfully with proration"
            }
        
        # New subscription - return checkout URL
        return {
            "checkout_url": checkout_url,
            "session_id": session_id,
            "modified": False
        }
    except ValueError as e:
        # User-friendly error (e.g., already on same plan)
        logger.warning(f"Subscription modification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating checkout session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create checkout session: {str(e)}"
        )


@router.post("/check-execution-internal")
async def check_execution_internal(request: Request, user_id: str = Body(..., embed=True)):
    """
    Internal endpoint to check if user can execute a workflow.
    Called by workflow server. Accepts user_id directly.
    Only accessible from localhost.
    """
    # Check if request is from localhost (for security)
    client_host = request.client.host if request.client else None
    if client_host not in ["127.0.0.1", "localhost", "::1"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only accessible from localhost"
        )
    
    can_execute, message = check_user_can_execute(user_id)
    
    return {
        "can_execute": can_execute,
        "message": message
    }


@router.post("/increment-execution-internal")
async def increment_execution_internal(request: Request, user_id: str = Body(..., embed=True)):
    """
    Internal endpoint to atomically check limit and increment execution count.
    Called by workflow server after successful execution.
    Only accessible from localhost.
    
    This endpoint uses atomic check-and-increment to prevent race conditions.
    """
    # Check if request is from localhost (for security)
    client_host = request.client.host if request.client else None
    if client_host not in ["127.0.0.1", "localhost", "::1"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only accessible from localhost"
        )
    
    # Atomically check limit and increment
    success, message = try_execute_and_increment(user_id)
    
    if not success:
        return {
            "success": False,
            "message": message
        }
    
    # Get updated status
    status_info = get_subscription_status(user_id)
    
    return {
        "success": True,
        "message": "Execution count incremented",
        "subscription_status": status_info
    }


@router.post("/create-portal-session")
async def create_portal_session(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Create a Stripe Customer Portal session for the user.
    Allows users to manage billing and view invoices in Stripe's hosted portal.
    
    Request body: { "return_url": str (optional) }
    
    Returns:
        { "portal_url": str }
    """
    body = await request.json()
    return_url = body.get("return_url")
    
    user_id = current_user["id"]
    
    # Get user's active subscription to find Stripe customer ID
    from app.repositories.subscription_repository import get_active_user_subscription
    subscription_data = get_active_user_subscription(user_id)
    
    if not subscription_data or not subscription_data.get("stripe_customer_id"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found. Customer portal is only available for users with active subscriptions."
        )
    
    stripe_customer_id = subscription_data["stripe_customer_id"]
    
    # Default return URL to profile page
    if not return_url:
        web_app_url = getattr(settings, "web_app_url", None)
        if web_app_url:
            return_url = f"{web_app_url}/profile"
        else:
            return_url = getattr(settings, "app_base_url", "http://localhost:5173") + "/profile"
    
    try:
        from app.stripe_service import create_customer_portal_session
        portal_url = create_customer_portal_session(
            user_id=user_id,
            customer_id=stripe_customer_id,
            return_url=return_url
        )
        
        return {
            "portal_url": portal_url
        }
    except ValueError as e:
        logger.warning(f"Customer portal session creation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating customer portal session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create customer portal session: {str(e)}"
        )


@router.post("/webhook")
async def webhook(request: Request):
    """
    Handle Stripe webhook events.
    This endpoint receives events from Stripe about subscription changes.
    """
    try:
        payload = await request.body()
        sig_header = request.headers.get("stripe-signature")

        if not sig_header:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing stripe-signature header",
            )

        # Handle webhook
        event_handled = handle_stripe_webhook(payload, sig_header)

        # Always return 2xx for successfully verified + processed/ignored events.
        return {"status": "success" if event_handled else "ignored"}
    except HTTPException:
        # Preserve intended status codes (e.g., 400 for bad requests).
        raise
    except ValueError as e:
        # Bad signature/payload - do not retry forever.
        logger.warning(f"Invalid Stripe webhook request: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error handling webhook: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Webhook processing failed: {str(e)}",
        )

