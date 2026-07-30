# Stripe Webhook Signature Verification Troubleshooting

## Error: "Invalid signature: No signatures found matching the expected signature for payload"

This error means your `STRIPE_WEBHOOK_SECRET` environment variable is either:
- ❌ Not set in Railway
- ❌ Set to an empty string
- ❌ Using the wrong secret (e.g., Stripe CLI secret instead of webhook endpoint secret)
- ❌ Has typos or extra spaces

## Quick Fix

### 1. Get the Correct Webhook Signing Secret

**Important:** You need the webhook endpoint secret, NOT the Stripe CLI secret!

1. Go to [Stripe Dashboard](https://dashboard.stripe.com/webhooks)
2. Click on your webhook endpoint (the one pointing to your Railway URL)
3. In the **Signing secret** section, click **Reveal** or **Click to reveal**
4. Copy the secret (it starts with `whsec_...`)

**The secret should look like:**
```
whsec_1234567890abcdefghijklmnopqrstuvwxyz...
```

### 2. Add to Railway

1. Go to Railway Dashboard → Your Service → **Variables**
2. Add or update:
   - **Variable name:** `STRIPE_WEBHOOK_SECRET`
   - **Value:** Paste the secret from Step 1 (no quotes, no spaces)
3. **Save** (Railway will automatically redeploy)

### 3. Verify Setup

After adding the variable, check:

1. **Railway Variables:**
   - ✅ `STRIPE_WEBHOOK_SECRET` is set
   - ✅ Value starts with `whsec_`
   - ✅ No extra spaces or quotes

2. **Stripe Webhook Endpoint:**
   - ✅ URL matches: `https://your-railway-url.up.railway.app/api/subscription/webhook`
   - ✅ Status is "Enabled"
   - ✅ Events are selected (checkout.session.completed, etc.)

3. **Test:**
   - Try creating a subscription again
   - Check Railway logs - should see successful webhook processing
   - Check Stripe Dashboard → Webhooks → Recent events (should show green checkmarks)

## Common Mistakes

### ❌ Using Stripe CLI Secret
**Wrong:** Using the secret from `stripe listen` command
```
whsec_... (from CLI)
```
**Correct:** Use the webhook endpoint secret from Stripe Dashboard

### ❌ Wrong Variable Name
**Wrong:** `STRIPE_WEBHOOK_KEY`, `WEBHOOK_SECRET`, etc.
**Correct:** `STRIPE_WEBHOOK_SECRET` (exact name)

### ❌ Extra Spaces/Quotes
**Wrong:**
```
STRIPE_WEBHOOK_SECRET = "whsec_..."
STRIPE_WEBHOOK_SECRET = 'whsec_...'
STRIPE_WEBHOOK_SECRET = whsec_... (with trailing space)
```
**Correct:**
```
STRIPE_WEBHOOK_SECRET = whsec_...
```

### ❌ Using Test Mode Secret for Live Mode (or vice versa)
- Make sure you're using the secret from the correct mode (test vs live)
- Test mode secrets start with `whsec_test_...`
- Live mode secrets start with `whsec_live_...`

## Verification Steps

1. **Check Railway Logs:**
   After setting the variable, you should see:
   ```
   Received Stripe webhook: checkout.session.completed (event_id: evt_...)
   ```
   Instead of signature errors.

2. **Check Stripe Dashboard:**
   - Go to **Developers** → **Webhooks** → Your endpoint
   - Click on **Recent events**
   - Events should show ✅ (green checkmark) for successful delivery
   - Click on an event to see the response (should be 200 OK)

3. **Test Webhook:**
   - In Stripe Dashboard → Webhooks → Your endpoint
   - Click **Send test webhook**
   - Select `checkout.session.completed`
   - Click **Send test webhook**
   - Check Railway logs for successful processing

## Still Not Working?

1. **Double-check the secret:**
   - Copy it again from Stripe Dashboard
   - Make sure it's the full secret (usually 64+ characters)
   - Verify no extra characters were copied

2. **Verify webhook URL:**
   - Test the URL in browser: `https://your-railway-url.up.railway.app/api/subscription/webhook`
   - Should return a method not allowed error (not 404)
   - This confirms the endpoint exists

3. **Check Railway deployment:**
   - Make sure Railway redeployed after adding the variable
   - Check deployment logs for any errors
   - Verify the variable is actually set in the running container

4. **Check Stripe webhook configuration:**
   - Make sure you're using the correct Stripe account (test vs live)
   - Verify the webhook endpoint is enabled
   - Check that events are selected
