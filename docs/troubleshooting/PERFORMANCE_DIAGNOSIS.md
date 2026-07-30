# Performance Diagnosis Guide for Profile Page

## Current Situation

When navigating to the Profile page, the following API calls are made:

1. **`/auth/me`** - Gets user info
2. **`/api/subscription/status`** - Gets subscription status

## Database Queries Analysis

### `/api/subscription/status` endpoint makes:

1. **`get_user_subscription(user_id)`** - Queries `subscriptions` table
   ```sql
   SELECT * FROM subscriptions WHERE user_id = ?
   ```

2. **`get_user_usage(user_id)`** - Queries `usage` table
   ```sql
   SELECT * FROM usage WHERE user_id = ?
   ```

3. **`check_user_can_execute(user_id)`** - Queries both tables again
   - Checks subscription status
   - Checks usage limits
   - Potentially queries both tables again

4. **`get_monthly_workflow_limit_from_stripe(stripe_price_id)`** - May call Stripe API cache

**Total: 3-4 separate database queries per profile page load**

## Potential Issues

### 1. Database Connection Latency (Supabase Free Plan)
- **Issue:** Supabase free plan has connection limits and may be slower
- **Symptoms:** Slow queries, connection timeouts
- **Check:** Railway logs for database connection errors

### 2. Missing Database Indexes
- **Check:** Are indexes on `user_id` columns working?
- **Tables:** `subscriptions.user_id`, `usage.user_id` should be indexed

### 3. Multiple Separate Queries
- **Issue:** Each query is a separate database round-trip
- **Solution:** Could combine queries or use JOINs

### 4. Network Latency
- **Issue:** Railway → Supabase connection may be slow
- **Check:** Connection pooler vs direct connection

## What I Need to Help Diagnose

Please provide the following information:

### 1. Railway Logs
When you navigate to the profile page, check Railway logs and look for:
- Database query timings
- Connection errors
- Any slow query warnings

**Command to check logs:**
```bash
# In Railway dashboard, go to your service → Deployments → View logs
# Or use Railway CLI if you have it
```

### 2. Network Timing
Open browser DevTools (F12) → Network tab:
- Navigate to Profile page
- Check timing for:
  - `/auth/me` request
  - `/api/subscription/status` request
- Note: **Total time**, **Waiting time**, **Content Download time**

### 3. Database Connection String
Check your `DATABASE_URL` in Railway:
- Are you using Supabase connection pooler (port 6543)?
- Or direct connection (port 5432)?
- Connection pooler is usually faster

### 4. Supabase Dashboard
Check Supabase dashboard:
- **Database** → **Connection Pooling** → Check if pooler is enabled
- **Database** → **Logs** → Check for slow queries
- **Settings** → **Database** → Check connection limits

### 5. Test Individual Endpoints
Test each endpoint separately to see which is slow:

```bash
# Test /auth/me
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://your-railway-url.up.railway.app/auth/me

# Test /api/subscription/status
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://your-railway-url.up.railway.app/api/subscription/status
```

## Quick Fixes to Try

### 1. Use Connection Pooler (Recommended)
If using Supabase, switch to connection pooler:
```
# Change from:
postgresql://postgres:password@db.project.supabase.co:5432/postgres

# To:
postgresql://postgres:password@db.project.supabase.co:6543/postgres
```

### 2. Enable Query Logging
Temporarily enable SQL query logging to see what's slow:
- In `api-server/app/database.py`, change `echo=False` to `echo=True`
- Check Railway logs for actual SQL queries and timings

### 3. Check Database Indexes
Verify indexes exist:
```sql
-- Run in Supabase SQL Editor
SELECT indexname, indexdef 
FROM pg_indexes 
WHERE tablename IN ('subscriptions', 'usage', 'users');
```

## Next Steps

Once you provide:
1. Network timing from browser DevTools
2. Railway logs showing query times
3. Your DATABASE_URL format (pooler vs direct)

I can:
- Identify which query is slow
- Optimize the database queries
- Combine multiple queries into one
- Add caching if needed
- Optimize the database connection
