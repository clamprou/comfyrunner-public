# Supabase API Keys vs Database Connection - Explained

## Important Distinction

**Supabase provides two different ways to interact with your database:**

1. **Direct PostgreSQL Connection** (What we're using) - Uses connection string with username/password
2. **Supabase REST API** - Uses API keys (anon/service_role)

## Current Setup: Direct PostgreSQL Connection

Your application uses **SQLAlchemy** to connect directly to PostgreSQL. For this, you need:

### Connection String Format:
```
postgresql://postgres:[DATABASE_PASSWORD]@db.[PROJECT-REF].supabase.co:6543/postgres?sslmode=require
```

**Where to get these values:**
- `[DATABASE_PASSWORD]` - Found in Supabase Dashboard → Settings → Database → Database Password
- `[PROJECT-REF]` - Your project reference (e.g., `your_project_ref`)

**This is NOT the same as API keys!**

## Supabase API Keys (Different Purpose)

Supabase provides two API keys:

1. **Anon (Public) Key** - For client-side operations
2. **Service Role (Secret) Key** - For server-side operations with elevated privileges

**These keys are used for:**
- Supabase REST API calls
- Supabase Auth API
- Supabase Storage API
- Supabase Realtime subscriptions

**These keys are NOT used for:**
- Direct PostgreSQL database connections ❌
- SQLAlchemy connections ❌
- Raw SQL queries ❌

## Why We Use Connection Strings

Your application uses **SQLAlchemy ORM** which requires a direct PostgreSQL connection. This gives you:

✅ Full SQL control
✅ Complex queries and transactions
✅ ORM features (relationships, migrations)
✅ Better performance for server-side operations

## Alternative: Using Supabase REST API

If you wanted to use API keys instead, you would need to:

1. **Completely refactor** your database layer
2. Replace SQLAlchemy with HTTP requests to Supabase REST API
3. Use Supabase client libraries instead of direct SQL
4. Lose ORM features and complex query capabilities

**This is NOT recommended** for your use case because:
- You'd lose SQLAlchemy's powerful ORM features
- Complex queries would be harder to implement
- You'd need to rewrite all database functions
- Performance would be worse (HTTP overhead)

## What You Need to Do

**For your current setup, you only need:**

1. **Database Connection String** (not API keys)
   - Get it from: Supabase Dashboard → Settings → Database → Connection String
   - Use the **URI** format
   - Replace `[YOUR-PASSWORD]` with your actual database password

2. **Add to `.env` file:**
   ```bash
   DATABASE_URL=postgresql://postgres:your_actual_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
   ```

## Summary

| What | Purpose | Used For |
|------|---------|----------|
| **Connection String** | Direct PostgreSQL access | SQLAlchemy, raw SQL, ORM |
| **API Keys** | Supabase REST API | HTTP API calls, client-side operations |

**Your application uses connection strings because it needs direct database access via SQLAlchemy.**

## Getting Your Database Password

1. Go to Supabase Dashboard
2. Settings → Database
3. Scroll to **Database Password** section
4. If you don't know it, click **Reset Database Password**
5. Copy the password and use it in your connection string

## Security Note

- **Connection String** contains your database password - keep it secret!
- **API Keys** are separate credentials for REST API - also keep them secret!
- Both should be in `.env` file (which is in `.gitignore`)
