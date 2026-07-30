# Database Migration Guide: SQLite to PostgreSQL

This document describes the migration from SQLite to PostgreSQL and how to set up the database for local development and production.

## Overview

The backend has been migrated from SQLite to PostgreSQL to support:
- Concurrent users
- Billing safety and atomic operations
- Better scalability
- Production-ready architecture

## Key Changes

1. **Database Engine**: PostgreSQL 14+ (replaces SQLite)
2. **ORM**: SQLAlchemy 2.0+ (replaces raw SQL)
3. **Migrations**: Alembic for schema versioning
4. **Connection Pooling**: QueuePool with configurable pool size
5. **Atomic Operations**: All usage tracking uses atomic SQL UPDATE statements
6. **UTC Timestamps**: All timestamps use TIMESTAMPTZ and UTC timezone

## Local Development Setup

### Option 1: Docker Compose (Recommended)

1. Start PostgreSQL:
```bash
cd api-server
docker-compose up -d
```

2. Set environment variable (or use default):
```bash
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/comfyrunner"
```

3. Run migrations:
```bash
cd api-server
alembic upgrade head
```

4. Start the API server:
```bash
python run.py
```

### Option 2: Local PostgreSQL Installation

1. Install PostgreSQL 14+ on your system

2. Create database:
```bash
createdb comfyrunner
# Or using psql:
psql -U postgres
CREATE DATABASE comfyrunner;
```

3. Set environment variable:
```bash
export DATABASE_URL="postgresql://postgres:your_password@localhost:5432/comfyrunner"
```

4. Run migrations:
```bash
cd api-server
alembic upgrade head
```

## Environment Variables

Add to your `.env` file:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/comfyrunner
```

For production, use a secure connection string:
```env
DATABASE_URL=postgresql://user:password@host:5432/dbname?sslmode=require
```

## Running Migrations

### Create a new migration (after model changes):
```bash
cd api-server
alembic revision --autogenerate -m "Description of changes"
```

### Apply migrations:
```bash
alembic upgrade head
```

### Rollback migration:
```bash
alembic downgrade -1
```

### Check current migration status:
```bash
alembic current
```

### View migration history:
```bash
alembic history
```

## Initial Migration

The initial migration creates these tables:
- `users` - User accounts
- `usage` - Usage tracking (trial and monthly)
- `subscriptions` - Stripe subscription data
- `stripe_events` - Webhook idempotency tracking

### Indexes Created:
- `users.email` (unique)
- `users.email_verification_token`
- `usage.user_id` (unique, foreign key)
- `usage.billing_period`
- `subscriptions.user_id` (unique, foreign key)
- `subscriptions.stripe_subscription_id` (unique)
- `subscriptions.stripe_customer_id`
- `stripe_events.processed_at`

### Foreign Keys:
- `usage.user_id` → `users.id` (ON DELETE CASCADE)
- `subscriptions.user_id` → `users.id` (ON DELETE CASCADE)

## Atomic Operations

All usage tracking operations are atomic:

```sql
UPDATE usage 
SET monthly_workflows_used = CASE 
    WHEN last_reset_date IS NULL OR last_reset_date <= NOW() THEN 1
    ELSE monthly_workflows_used + 1
END,
last_reset_date = CASE 
    WHEN last_reset_date IS NULL OR last_reset_date <= NOW() THEN :next_month_start
    ELSE last_reset_date
END
WHERE user_id = :user_id 
  AND (
    (last_reset_date IS NULL OR last_reset_date <= NOW())
    OR
    (last_reset_date > NOW() AND monthly_workflows_used < :monthly_limit)
  )
```

This ensures:
- Concurrent requests cannot exceed limits
- Monthly resets are atomic
- No race conditions

## Stripe Integration

The database stores Stripe subscription state synced via webhooks:
- `stripe_customer_id` - Stripe customer ID
- `stripe_subscription_id` - Stripe subscription ID (unique)
- `stripe_price_id` - Stripe price ID (from price metadata)
- `plan` - Subscription plan (basic, plus, pro)
- `status` - Subscription status (active, past_due, cancelled, etc.)
- `current_period_start` - Period start (TIMESTAMPTZ, UTC)
- `current_period_end` - Period end (TIMESTAMPTZ, UTC)
- `cancel_at_period_end` - Whether subscription cancels at period end

**Important**: The backend only updates subscription state via webhooks, not frontend callbacks.

## Timestamps

All timestamps are stored as `TIMESTAMPTZ` in PostgreSQL and handled as UTC in Python:

```python
from datetime import datetime, timezone

# Always use UTC
now = datetime.now(timezone.utc)
```

## Connection Pooling

Connection pooling is configured with:
- `pool_size=10` - Number of connections to maintain
- `max_overflow=20` - Additional connections beyond pool_size
- `pool_pre_ping=True` - Verify connections before using

## Production Considerations

1. **SSL/TLS**: Use SSL connection in production:
   ```
   DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require
   ```

2. **Connection Pooling**: Adjust pool size based on load:
   ```python
   engine = create_engine(
       settings.database_url,
       pool_size=20,  # Increase for high load
       max_overflow=40
   )
   ```

3. **Backups**: Set up regular PostgreSQL backups

4. **Monitoring**: Monitor connection pool usage and query performance

## Troubleshooting

### Migration fails with "relation already exists"
The tables may already exist. Check with:
```bash
psql -U postgres -d comfyrunner -c "\dt"
```

### Connection refused
- Ensure PostgreSQL is running: `docker-compose ps` or `systemctl status postgresql`
- Check connection string: `echo $DATABASE_URL`
- Verify network/firewall settings

### Migration out of sync
Reset and re-apply:
```bash
alembic downgrade base
alembic upgrade head
```

**Warning**: This will drop all tables. Only use in development!

## Data Migration from SQLite

If you have existing SQLite data to migrate:

1. Export data from SQLite (if needed):
```bash
sqlite3 users_db.sqlite .dump > export.sql
```

2. Import into PostgreSQL (manual or script required - tables have changed)

Note: The schema has changed significantly. Manual data migration may be required.

