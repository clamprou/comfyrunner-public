# Stripe Webhook Setup for Railway

## Required Webhook Events

When setting up your Stripe webhook endpoint in Railway, you need to listen to the following events:

### 1. **checkout.session.completed**
- **When it fires:** After a customer successfully completes a checkout session
- **What it does:** Creates a new subscription in your database when a user subscribes for the first time
- **Required:** ✅ Yes

### 2. **customer.subscription.updated**
- **When it fires:** When a subscription is modified (plan change, status change, etc.)
- **What it does:** Updates subscription details in your database (plan, status, billing period, etc.)
- **Required:** ✅ Yes

### 3. **customer.subscription.deleted**
- **When it fires:** When a subscription is cancelled or deleted
- **What it does:** Marks the subscription as cancelled in your database
- **Required:** ✅ Yes

### 4. **invoice.paid**
- **When it fires:** When a recurring invoice payment succeeds (subscription renewal)
- **What it does:** Updates subscription renewal dates and resets monthly workflow limits
- **Required:** ✅ Yes

### 5. **invoice.payment_failed**
- **When it fires:** When a payment attempt fails
- **What it does:** Updates subscription status to "past_due" so users can't execute workflows
- **Required:** ✅ Yes

## Setup Instructions

### Step 1: Get Your Railway Webhook URL

Your webhook endpoint URL will be:
```
https://your-railway-url.up.railway.app/api/subscription/webhook
```

Replace `your-railway-url.up.railway.app` with your actual Railway domain.

### Step 2: Create Webhook Endpoint in Stripe Dashboard

1. Go to [Stripe Dashboard](https://dashboard.stripe.com/)
2. Navigate to **Developers** → **Webhooks**
3. Click **Add endpoint**
4. Enter your Railway webhook URL:
   ```
   https://your-railway-url.up.railway.app/api/subscription/webhook
   ```
5. Under **Events to send**, select **Select events** and choose these 5 events:
   - `checkout.session.completed`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.paid`
   - `invoice.payment_failed`
6. Click **Add endpoint**

### Step 3: Get Webhook Signing Secret

1. After creating the endpoint, click on it
2. Under **Signing secret**, click **Reveal** or **Click to reveal**
3. Copy the signing secret (starts with `whsec_...`)

### Step 4: Add Webhook Secret to Railway

1. Go to Railway dashboard → your service → **Variables**
2. Add a new variable:
   - **Name:** `STRIPE_WEBHOOK_SECRET`
   - **Value:** Paste the webhook signing secret from Step 3
3. Save

### Step 5: Test the Webhook

1. In Stripe Dashboard → Webhooks → your endpoint
2. Click **Send test webhook**
3. Select one of the events (e.g., `checkout.session.completed`)
4. Click **Send test webhook**
5. Check Railway logs to verify the webhook was received and processed

## Verification

After setup, you can verify webhooks are working:

1. **Check Railway logs** - You should see log entries like:
   ```
   Received Stripe webhook: checkout.session.completed (event_id: evt_...)
   ```

2. **Test with a real subscription:**
   - Create a test subscription through your app
   - Check Railway logs for webhook events
   - Verify subscription appears in your database

3. **Check Stripe Dashboard:**
   - Go to **Developers** → **Webhooks** → your endpoint
   - View **Recent events** to see delivery status
   - Green checkmarks = successful delivery

## Troubleshooting

### Webhook Not Receiving Events

- ✅ Verify webhook URL is correct and accessible
- ✅ Check Railway service is running
- ✅ Verify `STRIPE_WEBHOOK_SECRET` is set in Railway
- ✅ Check Railway logs for errors

### Webhook Signature Verification Failed

- ✅ Ensure `STRIPE_WEBHOOK_SECRET` matches the signing secret from Stripe
- ✅ Make sure you're using the correct secret for the correct endpoint
- ✅ Check for typos or extra spaces in the secret

### Events Not Processing

- ✅ Check Railway logs for specific error messages
- ✅ Verify all 5 required events are selected in Stripe
- ✅ Check database connection is working
- ✅ Verify user_id is in checkout session metadata

## Important Notes

- **Idempotency:** The webhook handler automatically prevents duplicate processing using the `stripe_events` table
- **Event Ordering:** The handler checks event timestamps to prevent out-of-order events from overwriting newer state
- **Security:** Always use HTTPS for webhook URLs (Railway provides this automatically)
- **Testing:** Use Stripe's test mode webhooks for development, and live mode for production
