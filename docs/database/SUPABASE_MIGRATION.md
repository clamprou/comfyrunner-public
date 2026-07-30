# Supabase Database Migration Guide

This guide explains how to migrate from local PostgreSQL (Docker) to Supabase cloud database.

## Important: Connection String vs API Keys

**Note:** This migration uses **Database Connection Strings**, not Supabase API keys. API keys are for the REST API, while connection strings are for direct PostgreSQL access (which SQLAlchemy requires). See `SUPABASE_API_KEYS_EXPLAINED.md` for clarification.

## What is Supabase?

Supabase is an open-source Firebase alternative that provides a managed PostgreSQL database. It's perfect for production deployments and eliminates the need to manage your own database server.

## Migration Steps

### 1. Create a Supabase Project

1. Go to [https://supabase.com](https://supabase.com)
2. Sign up or log in
3. Create a new project
4. Wait for the project to be provisioned (takes a few minutes)

### 2. Get Your Database Connection String

1. In your Supabase dashboard, go to **Settings** → **Database**
2. Scroll down to **Connection String**
3. Select **URI** format
4. Copy the connection string. It will look like:
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
   ```
5. Replace `[YOUR-PASSWORD]` with your actual database password (found in the same settings page)

### 3. Set Up Environment Variable

Add the connection string to your `.env` file in the `api-server` directory:

```bash
# Supabase Database Connection
DATABASE_URL=postgresql://postgres:your_password_here@db.your_project_ref.supabase.co:5432/postgres?sslmode=require
```

**Important Notes:**
- Replace `your_password_here` with your actual Supabase database password
- Replace `your_project_ref` with your actual Supabase project reference
- The `?sslmode=require` parameter ensures SSL encryption (required for Supabase)

### 4. Run Database Migrations

After setting up the connection string, run Alembic migrations to create/update your database schema:

```bash
cd api-server
alembic upgrade head
```

This will create all necessary tables in your Supabase database.

### 5. (Optional) Migrate Existing Data

If you have existing data in a local PostgreSQL database, you can export and import it:

#### Export from Local Database:
```bash
pg_dump -h localhost -U postgres -d comfyrunner > backup.sql
```

#### Import to Supabase:
```bash
psql "postgresql://postgres:your_password@db.your_project_ref.supabase.co:5432/postgres?sslmode=require" < backup.sql
```

**Note:** Make sure to replace the connection string with your actual Supabase credentials.

### 6. Verify Connection

Start your API server and verify it connects to Supabase:

```bash
python run.py
```

Check the logs to ensure there are no connection errors.

## Configuration Files

The following files have been updated to support Supabase:

- `app/config.py` - Database URL configuration with Supabase support
- `app/database.py` - SSL connection handling for Supabase
- `docker-compose.yml` - Marked as optional (local development only)
- `alembic/env.py` - Already uses `settings.database_url` (no changes needed)

## Security Best Practices

1. **Never commit your `.env` file** - It contains sensitive credentials
2. **Use environment variables** - In production, set `DATABASE_URL` as an environment variable rather than in `.env`
3. **Rotate passwords regularly** - Update your Supabase database password periodically
4. **Use connection pooling** - The application already uses SQLAlchemy connection pooling (configured in `database.py`)

## Troubleshooting

### Connection Timeout

If you see errors like `Connection timed out` or `Connection refused`:

1. **Check Supabase IP Allowlist** (Most Common Issue):
   - Go to Supabase Dashboard → Settings → Database
   - Scroll to **Connection Pooling** section
   - Under **Allowed IP addresses**, make sure your IP is added
   - Click **Add IP address** and add your current IP
   - For development, you can temporarily allow all IPs (0.0.0.0/0) - **NOT recommended for production**

2. **Verify Connection String**:
   - Ensure the connection string includes the port: `:5432`
   - Check that `?sslmode=require` is included
   - Verify the password is correct (no extra spaces or special characters)

3. **Network/Firewall Issues**:
   - Check if your firewall is blocking port 5432
   - Try connecting from a different network
   - Verify Supabase project is active (not paused)

4. **Use Connection Pooling** (Recommended for Supabase):
   - Supabase provides a connection pooler on port 6543
   - Use: `postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require`
   - This is more reliable than direct connections on port 5432

### SSL Certificate Error
- Make sure `?sslmode=require` is in your connection string
- For development, you can use `?sslmode=prefer` (less secure, not recommended for production)

### Migration Errors
- Ensure you're using the latest Alembic migrations: `alembic upgrade head`
- Check that your Supabase database has the necessary permissions
- Verify the connection string is correct before running migrations

### Authentication Failed
- Double-check your database password in Supabase Settings → Database
- Ensure the password in your connection string matches exactly (no extra spaces)

## Local Development vs Production

- **Local Development**: You can still use `docker-compose.yml` for local PostgreSQL if preferred
- **Production**: Use Supabase for better reliability, backups, and scalability

To switch between local and Supabase, simply change the `DATABASE_URL` in your `.env` file.

## Additional Resources

- [Supabase Documentation](https://supabase.com/docs)
- [Supabase Database Guide](https://supabase.com/docs/guides/database)
- [PostgreSQL Connection Strings](https://www.postgresql.org/docs/current/libpq-connect.html#LIBPQ-CONNSTRING)
