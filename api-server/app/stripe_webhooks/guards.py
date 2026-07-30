import stripe
from datetime import datetime, timezone

from app.stripe_service import logger
from app.repositories.stripe_event_repository import (
    is_stripe_event_processed,
    mark_stripe_event_processed,
)


def _should_process_subscription_event(event: dict, subscription_id: str) -> bool:
    """
    Check if a subscription-related event should be processed based on timestamp.
    
    Fetches current subscription from Stripe and compares event timestamp with
    subscription's updated timestamp to prevent out-of-order events from overwriting newer state.
    
    Args:
        event: Stripe webhook event object
        subscription_id: Stripe subscription ID
    
    Returns:
        True if event should be processed (event is newer or equal), False if event is older
    """
    try:
        # Get event timestamp
        event_created = event.get("created")
        if not event_created:
            # If event has no timestamp, process it (shouldn't happen, but be safe)
            logger.warning(f"Event {event.get('id')} has no created timestamp, processing anyway")
            return True
        
        event_timestamp = datetime.fromtimestamp(event_created, tz=timezone.utc)
        
        # Fetch current subscription from Stripe to get its updated timestamp
        try:
            current_subscription = stripe.Subscription.retrieve(subscription_id)
            
            # Get subscription's updated timestamp (when it was last modified in Stripe)
            # Stripe subscriptions have 'updated' field which is a Unix timestamp
            subscription_updated = current_subscription.get("updated")
            if subscription_updated:
                subscription_timestamp = datetime.fromtimestamp(subscription_updated, tz=timezone.utc)
                
                # Only process if event is newer than or equal to current subscription state
                if event_timestamp < subscription_timestamp:
                    logger.info(
                        f"Skipping event {event.get('id')} for subscription {subscription_id}: "
                        f"event timestamp ({event_timestamp.isoformat()}) is older than "
                        f"current subscription state ({subscription_timestamp.isoformat()})"
                    )
                    return False
                else:
                    logger.debug(
                        f"Processing event {event.get('id')}: event timestamp ({event_timestamp.isoformat()}) "
                        f"is newer than or equal to subscription state ({subscription_timestamp.isoformat()})"
                    )
                    return True
            else:
                # No updated timestamp on subscription, process the event
                logger.debug(f"Subscription {subscription_id} has no updated timestamp, processing event")
                return True
                
        except stripe.error.StripeError as e:
            # If we can't retrieve subscription, log warning but process event anyway
            # (subscription might have been deleted, or API issue)
            logger.warning(f"Could not retrieve subscription {subscription_id} to check timestamp: {e}. Processing event anyway.")
            return True
            
    except Exception as e:
        # If timestamp comparison fails, process event anyway (fail open)
        logger.warning(f"Error checking event timestamp for subscription {subscription_id}: {e}. Processing event anyway.")
        return True

