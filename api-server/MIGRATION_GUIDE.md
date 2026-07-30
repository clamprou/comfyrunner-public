# Migration Guide: Adding `plan` Column to Users Table

## Overview

The codebase has been refactored to use `users.plan` as the single source of truth for workflow access checks. This migration adds the `plan` column to the `users` table.

## Migration Steps

### 1. Run the Alembic Migration

From the `api-server` directory, run:

```bash
cd api-server
alembic upgrade head
```

This will:
- Add the `plan` column to the `users` table (nullable String)
- Create an index on the `plan` column for faster access checks
- Migrate existing data: populate `plan` from active subscriptions for users who have them
- Users without active subscriptions will have `plan = NULL` (trial)

### 2. Verify the Migration

Check that the column was added successfully:

```sql
-- Check if column exists
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'users' AND column_name = 'plan';

-- Check index
SELECT indexname 
FROM pg_indexes 
WHERE tablename = 'users' AND indexname = 'ix_users_plan';

-- Check data migration (should show users with active subscriptions have plan set)
SELECT id, email, plan
FROM users
LIMIT 10;
```

## Temporary Fallback (Already Implemented)

The code includes a temporary fallback (`_get_user_plan_safe`) that handles the migration period:

- **If `plan` column exists**: Uses `user.plan` directly (normal operation)
- **If `plan` column doesn't exist**: Falls back to querying active subscriptions (temporary during migration)

This allows the code to work **both before and after** the migration, but you should run the migration as soon as possible for optimal performance.

## After Migration

Once the migration is complete:

1. ✅ The `plan` column will be populated for all users with active subscriptions
2. ✅ New webhooks will automatically update `user.plan` when subscriptions change
3. ✅ Access checks will use `user.plan` directly (no subscription queries in execution path)
4. ✅ Better performance: No subscription table queries in workflow execution path

## Rollback (if needed)

If you need to rollback the migration:

```bash
cd api-server
alembic downgrade -1
```

This will:
- Drop the index on `plan`
- Drop the `plan` column
- **Note**: Data in the `plan` column will be lost (but can be restored from subscriptions table)

## Troubleshooting

### Error: "column 'plan' does not exist"

If you see this error, it means the migration hasn't been run yet. Run:

```bash
cd api-server
alembic upgrade head
```

### Error: "relation 'users' does not exist"

This means the database tables haven't been created yet. Run:

```bash
cd api-server
alembic upgrade head
```

This will create all tables including the `users` table with the `plan` column.

### Users not showing correct plan after migration

The migration populates `plan` from active subscriptions. If a user should have a plan but doesn't:

1. Check if they have an active subscription:
   ```sql
   SELECT * FROM subscriptions
   WHERE user_id = 'user-id-here' AND status = 'active';
   ```

2. If they do, manually update the plan:
   ```sql
   UPDATE users
   SET plan = 'basic'  -- or 'plus' or 'pro'
   WHERE id = 'user-id-here';
   ```

3. Or wait for the next Stripe webhook to update it automatically

## Important Notes

- The fallback code is **temporary** and should be removed after migration is complete
- The fallback queries subscriptions, which is slower than using `user.plan` directly
- For production, run the migration during low-traffic periods if possible
- The migration is **safe** - it doesn't modify or delete any existing data
