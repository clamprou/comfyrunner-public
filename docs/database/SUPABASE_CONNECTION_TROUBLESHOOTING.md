# Supabase Connection Troubleshooting Guide

## Common Error: Connection Timeout

If you see errors like:
```
connection to server at "your_project_ref.supabase.co" (104.18.38.10), port 6543 failed: Connection timed out
```

This means your application cannot connect to Supabase. Here's how to fix it:

## Solution 1: Add Your IP to Supabase Allowlist (Recommended for Port 5432)

If you're using port **5432** (direct connection), you need to add your IP address:

1. Go to [Supabase Dashboard](https://supabase.com/dashboard)
2. Select your project
3. Go to **Settings** → **Database**
4. Scroll to **Connection Pooling** section
5. Under **Allowed IP addresses**, click **Add IP address**
6. Add your current IP address
   - You can find your IP at: https://whatismyipaddress.com/
   - Or use `0.0.0.0/0` for development (allows all IPs - **NOT recommended for production**)
7. Click **Save**
8. Wait a few seconds for changes to propagate
9. Try connecting again

## Solution 2: Use Connection Pooler (Port 6543) - Easiest Fix

The connection pooler on port **6543** is more reliable and doesn't require IP allowlist configuration:

1. Update your `.env` file:
   ```bash
   # Change port from 5432 to 6543
   DATABASE_URL=postgresql://postgres:your_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
   ```

2. Restart your application

**Note:** Port 6543 uses Supabase's connection pooler which handles IP restrictions automatically.

## Solution 3: Verify Your Connection String

Make sure your connection string is correct:

```bash
# Format:
postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:[PORT]/postgres?sslmode=require

# Example:
postgresql://postgres:MySecurePassword123@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

**Check:**
- ✅ Username is `postgres`
- ✅ Password is your actual database password (from Supabase Dashboard → Settings → Database)
- ✅ Host is `db.[your-project-ref].supabase.co`
- ✅ Port is `6543` (pooler) or `5432` (direct)
- ✅ Database name is `postgres`
- ✅ `?sslmode=require` is included

## Solution 4: Check Firewall/Network

1. **Windows Firewall:**
   - Check if Windows Firewall is blocking port 5432 or 6543
   - Temporarily disable firewall to test (re-enable after testing!)

2. **Corporate/Network Firewall:**
   - Some networks block outbound database connections
   - Try from a different network (mobile hotspot, home network)

3. **VPN:**
   - If using VPN, try disconnecting it
   - Or ensure VPN allows database connections

## Solution 5: Verify Supabase Project Status

1. Go to Supabase Dashboard
2. Check that your project is **Active** (not paused)
3. Paused projects don't accept connections

## Solution 6: Test Connection Manually

You can test the connection using `psql` (PostgreSQL client):

```bash
# Install psql if needed (comes with PostgreSQL)
# Then test connection:
psql "postgresql://postgres:your_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require"
```

If `psql` can't connect, the issue is network/firewall related, not your application code.

## Quick Checklist

- [ ] Using port 6543 (connection pooler) instead of 5432
- [ ] Connection string includes `?sslmode=require`
- [ ] Database password is correct (check Supabase Dashboard)
- [ ] IP address added to allowlist (if using port 5432)
- [ ] Firewall is not blocking the connection
- [ ] Supabase project is active (not paused)
- [ ] Network allows outbound database connections

## Still Having Issues?

1. **Check Application Logs:**
   - Look for detailed error messages
   - The error will tell you if it's a connection timeout, authentication failure, etc.

2. **Try Port 6543 First:**
   - This is the easiest solution and usually works immediately
   - No IP allowlist configuration needed

3. **Verify in Supabase Dashboard:**
   - Settings → Database → Connection String
   - Copy the exact connection string and replace `[YOUR-PASSWORD]` with your actual password

4. **Test with Simple Connection:**
   - Use a PostgreSQL client (like pgAdmin or DBeaver) to test the connection
   - If it works there, the issue is in your application configuration
   - If it doesn't work, the issue is with Supabase/network settings

## Common Mistakes

❌ **Wrong:** `postgresql://postgres:password@db.project.supabase.co/postgres` (missing port)
✅ **Correct:** `postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require`

❌ **Wrong:** Using API keys instead of connection string
✅ **Correct:** Use database connection string with username/password

❌ **Wrong:** Missing `?sslmode=require` parameter
✅ **Correct:** Always include SSL mode for Supabase

❌ **Wrong:** Using port 5432 without IP allowlist
✅ **Correct:** Use port 6543 (pooler) or add IP to allowlist for 5432
