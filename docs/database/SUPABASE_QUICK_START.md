# Supabase Quick Start Guide

## Important: Connection String vs API Keys

**You need a Database Connection String, NOT API keys!**

- **Connection String** = For direct PostgreSQL access (what we use)
- **API Keys** = For Supabase REST API (different purpose)

See `SUPABASE_API_KEYS_EXPLAINED.md` for details.

## Where to Put Your Supabase Credentials

### Step 1: Get Your Supabase Connection String

1. Go to your Supabase project dashboard: https://supabase.com/dashboard
2. Select your project
3. Go to **Settings** → **Database**
4. Scroll to **Connection String** section
5. Select **URI** tab
6. Copy the connection string (it looks like this):
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
   ```

### Step 2: Get Your Database Password

1. In the same **Settings** → **Database** page
2. Look for **Database Password** section
3. If you don't know it, click **Reset Database Password** to set a new one
4. Copy the password

### Step 3: Update Your Connection String for Connection Pooler

**Important:** Use port **6543** (connection pooler) instead of 5432. This is more reliable and doesn't require IP allowlist configuration.

Replace `[YOUR-PASSWORD]` in the connection string with your actual password, change port to **6543**, and add SSL parameter:

```
postgresql://postgres:your_actual_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

**Key points:**
- Port must be **6543** (connection pooler) - not 5432
- Add `?sslmode=require` at the end
- Replace `[YOUR-PASSWORD]` with your actual database password

### Step 4: Add to Your .env File

Create or edit the `.env` file in the `api-server` directory:

```bash
# Location: api-server/.env

DATABASE_URL=postgresql://postgres:your_actual_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

**Important:**
- Replace `your_actual_password` with your Supabase database password
- Replace `your_project_ref` with your actual Supabase project reference (from the connection string)
- **Port must be 6543** (connection pooler) - this is the recommended option
- Keep the `?sslmode=require` parameter (required for Supabase SSL connections)

**Why port 6543?** The connection pooler handles IP allowlist automatically and is more reliable. See `HOW_TO_USE_CONNECTION_POOLER.md` for details.

### Step 5: Run Migrations

After setting up the connection string, run database migrations:

```bash
cd api-server
alembic upgrade head
```

### Step 6: Start Your Server

```bash
python run.py
```

Your application should now connect to Supabase!

## Example .env File

Here's a complete example `.env` file with Supabase:

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-key-here
JWT_SECRET=your-secret-key-min-32-chars-long

# Supabase Database (Production)
DATABASE_URL=postgresql://postgres:MySecurePassword123@db.abcdefghijklmnop.supabase.co:5432/postgres?sslmode=require

# Server Configuration
HOST=127.0.0.1
PORT=8001
```

## Security Notes

- **Never commit your `.env` file** to version control
- The `.env` file should be in `.gitignore` (check that it is)
- In production, consider using environment variables instead of `.env` file
- Keep your database password secure and rotate it periodically

## Troubleshooting

### Connection Timeout / Connection Refused

**Most Common Issue: IP Allowlist**

Supabase blocks connections from IPs that aren't in the allowlist:

1. Go to Supabase Dashboard → Settings → Database
2. Scroll to **Connection Pooling** section
3. Under **Allowed IP addresses**, click **Add IP address**
4. Add your current IP address (or use `0.0.0.0/0` for development - not recommended for production)
5. Save and try connecting again

**Alternative: Use Connection Pooler (Port 6543)**

Instead of port 5432, use Supabase's connection pooler on port 6543:

```bash
DATABASE_URL=postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require
```

The pooler is more reliable and doesn't require IP allowlist configuration.

**Other Issues:**

- **SSL error?** - Make sure `?sslmode=require` is in your connection string
- **Authentication failed?** - Double-check your database password, ensure no extra spaces
- **Connection timeout?** - Check firewall settings, verify Supabase project is active

For more details, see `SUPABASE_MIGRATION.md`.
