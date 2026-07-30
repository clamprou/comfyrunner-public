import stripe


def _extract_webhook_context(event: dict, data: dict) -> dict:
    """
    Extract common context fields from webhook event for structured logging.
    
    Returns dict with: event_id, event_type, customer_id, subscription_id
    """
    event_id = event.get("id")
    event_type = event.get("type")
    
    # Try to extract customer_id and subscription_id from various event types
    customer_id = None
    subscription_id = None
    
    # For subscription events
    if event_type and "subscription" in event_type:
        subscription_id = data.get("id")
        customer_id = data.get("customer")
    # For invoice events
    elif event_type and "invoice" in event_type:
        subscription_id = data.get("subscription")
        if not subscription_id:
            # Check nested location
            parent = data.get("parent", {})
            if parent:
                subscription_details = parent.get("subscription_details", {})
                if subscription_details:
                    subscription_id = subscription_details.get("subscription")
        customer_id = data.get("customer")
    # For checkout events
    elif event_type and "checkout" in event_type:
        subscription_id = data.get("subscription")
        customer_id = data.get("customer")
        if not customer_id and subscription_id:
            # Try to get from subscription if available
            try:
                subscription = stripe.Subscription.retrieve(subscription_id)
                customer_id = subscription.get("customer")
            except Exception:
                pass
    
    return {
        "event_id": event_id,
        "event_type": event_type,
        "customer_id": customer_id,
        "subscription_id": subscription_id
    }

