# Stripe Price Metadata Setup

## Overview

The application uses Stripe price metadata to store monthly workflow limits for each subscription plan. This allows you to change limits without code changes.

## Setting Up Metadata

### Step 1: Access Your Prices in Stripe

1. Go to [Stripe Dashboard](https://dashboard.stripe.com/)
2. Navigate to **Products** → Click on your product
3. Find the **Prices** section
4. Click on each price (Basic, Plus, Pro)

### Step 2: Add Metadata

For each price, add the following metadata:

**Key:** `monthly_workflow_limit`  
**Value:** 
- Basic: `500`
- Plus: `2000`
- Pro: `5000`

### Step 3: Verify Metadata

After adding metadata, verify it appears correctly:
- The metadata should show as a key-value pair
- Key must be exactly: `monthly_workflow_limit` (case-sensitive)
- Value must be a number (as a string)

## Troubleshooting

### Warning: "could not fetch monthly_workflow_limit from Stripe"

If you see this warning in logs:

1. **Check metadata key spelling:**
   - Must be exactly: `monthly_workflow_limit`
   - Case-sensitive
   - No spaces or special characters

2. **Check metadata value:**
   - Must be a number (e.g., `500`, `2000`, `5000`)
   - Not `"500"` with quotes in the UI (Stripe handles this)

3. **Verify Stripe API key:**
   - Check `STRIPE_SECRET_KEY` is set in Railway
   - Must be the correct key (test vs live mode)

4. **Check price ID:**
   - Verify the `stripe_price_id` in your database matches the price ID in Stripe
   - Price IDs start with `price_...`

5. **Cache refresh:**
   - Metadata is cached for 5 minutes
   - Wait 5 minutes after adding metadata, or restart the server

### Testing Metadata

You can test if metadata is accessible:

```python
import stripe
stripe.api_key = "your_secret_key"
price = stripe.Price.retrieve("price_xxxxx")
print(price.metadata)
```

Should output:
```
{'monthly_workflow_limit': '500'}  # or 2000, 5000
```

## Fallback Behavior

If metadata cannot be fetched, the application uses fallback limits:
- Basic: 500 executions/month
- Plus: 2000 executions/month
- Pro: 5000 executions/month

The application will work correctly even if metadata is missing, but it's recommended to set it up properly to avoid warnings and enable dynamic limit changes.

## Best Practices

1. **Set metadata when creating prices** - Add metadata immediately when creating new prices
2. **Use consistent naming** - Always use `monthly_workflow_limit` as the key
3. **Test in test mode first** - Set up metadata in Stripe test mode, then replicate in live mode
4. **Document changes** - If you change limits, update your documentation
