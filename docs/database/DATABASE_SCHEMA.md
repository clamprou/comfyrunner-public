# Database Schema Documentation

This document describes the database schema for the ComfyRunner application. The database uses PostgreSQL with SQLAlchemy ORM.

## Overview

The database consists of 4 main tables:
- **users**: User accounts and authentication
- **usage**: Workflow execution usage tracking
- **subscriptions**: Stripe subscription records (historical)
- **stripe_events**: Webhook event idempotency tracking

## Tables

### 1. `users` Table

**Purpose**: Stores user account information, authentication data, and the resolved plan for access checks.

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | String (UUID) | PRIMARY KEY, NOT NULL | Unique user identifier (UUID v4) |
| `email` | String | UNIQUE, NOT NULL, INDEXED | User email address (unique) |
| `hashed_password` | String | NULLABLE | Bcrypt hashed password (NULL for OAuth users) |
| `email_verified` | Boolean | NOT NULL, DEFAULT: false | Whether email is verified |
| `email_verification_token` | String | NULLABLE, INDEXED | Token for email verification |
| `email_verification_token_expires` | DateTime (UTC) | NULLABLE | Token expiration timestamp |
| `terms_accepted_at` | DateTime (UTC) | NULLABLE | When user accepted terms of service |
| `privacy_accepted_at` | DateTime (UTC) | NULLABLE | When user accepted privacy policy |
| `plan` | String | NULLABLE, INDEXED | **Resolved plan for access checks**: `null` (trial), `"basic"`, `"plus"`, or `"pro"`. Updated by Stripe webhooks. |
| `created_at` | DateTime (UTC) | NOT NULL, AUTO | Record creation timestamp |
| `updated_at` | DateTime (UTC) | NOT NULL, AUTO | Record last update timestamp |

**Relationships**:
- One-to-One with `usage` (cascade delete)
- One-to-Many with `subscriptions` (cascade delete, historical records)

**Important Notes**:
- `plan` field is the **single source of truth** for workflow access checks
- `plan` is updated automatically by Stripe webhook handlers
- `plan = null` means user is on trial (free plan)
- `plan` values: `null` (trial), `"basic"`, `"plus"`, `"pro"`

**Indexes**:
- Primary key on `id`
- Unique index on `email`
- Index on `email_verification_token`
- Index on `plan` (for fast access checks)

---

### 2. `usage` Table

**Purpose**: Tracks workflow execution usage counters for trial and subscription plans.

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO INCREMENT | Internal record ID |
| `user_id` | String (UUID) | FOREIGN KEY → users.id, UNIQUE, NOT NULL, INDEXED | References user (CASCADE DELETE) |
| `trial_workflows_used` | Integer | NOT NULL, DEFAULT: 0 | Number of trial workflows executed (max: 5) |
| `monthly_workflows_used` | Integer | NOT NULL, DEFAULT: 0 | Number of monthly workflows executed (resets monthly) |
| `last_reset_date` | DateTime (UTC) | NULLABLE, INDEXED | Last monthly reset timestamp (for subscription plans) |
| `billing_period` | DateTime (UTC) | NULLABLE, INDEXED | Current billing period end date |
| `created_at` | DateTime (UTC) | NOT NULL, AUTO | Record creation timestamp |
| `updated_at` | DateTime (UTC) | NOT NULL, AUTO | Record last update timestamp |

**Relationships**:
- Many-to-One with `users` (via `user_id`)

**Important Notes**:
- One `usage` record per user (enforced by UNIQUE constraint on `user_id`)
- `trial_workflows_used`: Used when `user.plan = null` (trial), limit is 5
- `monthly_workflows_used`: Used when `user.plan` is `"basic"`, `"plus"`, or `"pro"`, limits vary by plan:
  - `basic`: 500 workflows/month
  - `plus`: 2000 workflows/month
  - `pro`: 5000 workflows/month
- Monthly counters reset automatically on the 1st of each month
- Atomic increments prevent race conditions in concurrent requests

**Indexes**:
- Primary key on `id`
- Unique index on `user_id`
- Index on `last_reset_date` (for monthly reset queries)
- Index on `billing_period` (for monthly reset queries)

---

### 3. `subscriptions` Table

**Purpose**: Historical record of Stripe subscriptions. Used for audit trail and subscription history. **NOT used for access checks** (use `user.plan` instead).

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO INCREMENT | Internal record ID |
| `user_id` | String (UUID) | FOREIGN KEY → users.id, NOT NULL, INDEXED | References user (CASCADE DELETE) |
| `stripe_customer_id` | String | NULLABLE, INDEXED | Stripe customer ID |
| `stripe_subscription_id` | String | UNIQUE, NOT NULL, INDEXED | Stripe subscription ID (unique identifier) |
| `stripe_price_id` | String | NULLABLE | Stripe price ID (for plan identification) |
| `plan` | String | NULLABLE | Plan name: `"basic"`, `"plus"`, or `"pro"` |
| `status` | String | NULLABLE | Subscription status: `"active"`, `"past_due"`, `"cancelled"`, `"unpaid"`, etc. |
| `current_period_start` | DateTime (UTC) | NULLABLE | Current billing period start date |
| `current_period_end` | DateTime (UTC) | NULLABLE | Current billing period end date |
| `cancel_at` | DateTime (UTC) | NULLABLE | When subscription will be cancelled (if cancelling at period end) |
| `created_at` | DateTime (UTC) | NOT NULL, AUTO | Record creation timestamp |
| `updated_at` | DateTime (UTC) | NOT NULL, AUTO | Record last update timestamp |

**Relationships**:
- Many-to-One with `users` (via `user_id`)

**Important Notes**:
- **Multiple subscriptions per user allowed** (for historical records)
- Subscriptions are matched by `stripe_subscription_id`, NOT by `user_id`
- Cancelled subscriptions are never updated (they remain as historical records)
- When a new active subscription is created, old active subscriptions are auto-cancelled
- **This table is NOT queried in the execution path** - use `user.plan` for access checks
- Status values:
  - `"active"`: Subscription is active and grants access
  - `"past_due"`: Payment failed but within grace period (may grant access)
  - `"cancelled"`: Subscription cancelled (does not grant access)
  - `"unpaid"`: Payment failed, grace period expired (does not grant access)

**Indexes**:
- Primary key on `id`
- Index on `user_id` (for finding user's subscriptions)
- Unique index on `stripe_subscription_id` (for matching Stripe subscriptions)

---

### 4. `stripe_events` Table

**Purpose**: Tracks processed Stripe webhook events for idempotency (prevents duplicate processing).

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `event_id` | String | PRIMARY KEY | Stripe webhook event ID (unique) |
| `processed_at` | DateTime (UTC) | NOT NULL, AUTO, INDEXED | When the event was processed |

**Relationships**:
- None (standalone table)

**Important Notes**:
- Prevents duplicate webhook processing
- Events are checked before processing
- Old events can be cleaned up periodically

**Indexes**:
- Primary key on `event_id`
- Index on `processed_at` (for cleanup queries)

---

## Relationships Diagram

```
users (1) ──────< (1) usage
  │
  │
  │ (1)
  │
  └───────< (many) subscriptions

stripe_events (standalone)
```

## Key Business Logic

### Plan Resolution Flow

1. **Stripe Webhook** receives subscription event
2. **Webhook Handler** calls `update_user_subscription()`
3. **`update_user_subscription()`** updates subscription record AND calls `_update_user_plan_from_subscription()`
4. **`_update_user_plan_from_subscription()`** updates `user.plan`:
   - If subscription status is `"active"` or `"past_due"` → `user.plan = subscription.plan`
   - If subscription status is `"cancelled"` or no subscription → `user.plan = null` (trial)

### Access Check Flow

1. **`check_user_can_execute(user_id)`** is called
2. Delegates to **`can_execute_workflow(user_id)`**
3. **`can_execute_workflow()`** calls **`_resolve_workflow_access_context(user_id)`**
4. **`_resolve_workflow_access_context()`**:
   - Reads `user.plan` (no subscription queries)
   - Reads `usage` counters
   - Returns plan type, limit, and current usage
5. **`can_execute_workflow()`** checks if `current_usage < limit`

### Usage Increment Flow

1. **`try_execute_and_increment(user_id)`** is called
2. Reads `user.plan` to determine plan type
3. Gets limit from fallback values (no Stripe queries)
4. Atomically increments:
   - `trial_workflows_used` if `user.plan = null`
   - `monthly_workflows_used` if `user.plan` is subscription plan
5. Handles monthly resets automatically for subscription plans

## Plan Limits

| Plan | Monthly Limit | Trial Limit |
|------|---------------|-------------|
| Trial (`null`) | N/A | 5 workflows |
| Basic | 500 workflows | N/A |
| Plus | 2000 workflows | N/A |
| Pro | 5000 workflows | N/A |

## Common Queries

### Get User with Plan and Usage
```sql
SELECT u.id, u.email, u.plan, 
       us.trial_workflows_used, us.monthly_workflows_used
FROM users u
LEFT JOIN usage us ON u.id = us.user_id
WHERE u.id = :user_id;
```

### Get Active Subscriptions for User
```sql
SELECT * FROM subscriptions
WHERE user_id = :user_id
  AND status = 'active'
ORDER BY created_at DESC;
```

### Check if Webhook Event Processed
```sql
SELECT event_id FROM stripe_events
WHERE event_id = :event_id;
```

## Migration Notes

- The `plan` field on `users` table was added in a recent refactoring
- Existing users will have `plan = null` (trial) until webhooks update it
- The `plan` field is indexed for fast access checks
- Subscription table queries were removed from execution path for performance

## Important Constraints

1. **One usage record per user**: Enforced by UNIQUE constraint on `usage.user_id`
2. **One active subscription per user**: Enforced by application logic (auto-cancels old ones)
3. **Unique Stripe subscription IDs**: Enforced by UNIQUE constraint on `subscriptions.stripe_subscription_id`
4. **Cascade deletes**: Deleting a user deletes their usage and subscriptions automatically
