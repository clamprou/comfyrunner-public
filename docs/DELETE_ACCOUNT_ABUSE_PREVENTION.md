# Delete Account Abuse Prevention — Cooldown Design

## 1. Problem

Users can **delete their account** from the profile page (web app). Today:

- **Soft delete**: `deleted_at` is set, email is anonymized to `deleted-{user_id}@deleted.local`, password and tokens are cleared.
- **Lookups exclude deleted users**: `get_user_by_email()` and `get_user_by_id()` filter with `User.deleted_at.is_(None)`.

So after deletion:

- **Email signup**: The same email is no longer “taken” (no active user has it). A new account can be created with the same email.
- **OAuth (Google)**: `_create_or_get_google_user(email)` uses `get_user_by_email(email)`. Again, no active user → a **new user** is created with the same Google email.

**Abuse**: Create account → use trial/benefits → delete account → sign up again with same email/Google → repeat. That allows unlimited trials or other abuse.

**Constraint**: We must **not** keep actual PII of deleted users (GDPR/data minimization). So we cannot keep a plain list of “deleted emails” or “deleted Google IDs”.

---

## 2. Recommended Approach: Cooldown (Time-Limited Block)

Use a **cooldown** instead of a permanent ban: after an account is deleted, the same identity **cannot re-register for a fixed period** (e.g. 30 or 90 days). After the cooldown ends, they may sign up again.

- **On account deletion**: Before anonymizing, compute one or more **hashes** from the user’s identity data and insert them into a cooldown table with an **end time** (e.g. `now + cooldown_days`). Then anonymize/soft-delete as today.
- **On registration / OAuth**: Before creating a new user, compute the same hash(es) for the incoming identity. If any of them exist in the table **and** the cooldown has not yet expired, **reject** signup with a clear message (including when they can try again). If the cooldown has expired, allow signup (and optionally remove or ignore the expired row).

We still store only **irreversible hashes** — no plain emails or OAuth IDs — and we do not retain deleted user data beyond the hash + cooldown end time.

---

## 3. What to Hash (Identity Types)

We need a **stable, canonical** value that we can compute both at deletion time and at signup time.

### 3.1 Email (password and OAuth)

- **At deletion**: Use the user’s current `user.email` (before anonymization).
- **At signup**: Use the email from the request (register) or from OAuth userinfo.
- **Canonical form**: Normalize before hashing (e.g. lowercase, trim). Example: `normalized = email.strip().lower()`.
- **Hash**: `identity_hash = HMAC-SHA256(pepper, "email:" + normalized_email)` (or equivalent with a fixed prefix so we can extend to other identity types).

Storing one **email hash** per deleted user applies the cooldown to re-registration with the **same email** both for password signup and for Google (since we get the same email from Google).

### 3.2 OAuth provider identity (optional but recommended)

- **At deletion**: For each `UserAuthProvider` row with a non-null `provider_user_id`, use `provider + ":" + provider_user_id` (e.g. `google:108234567890123456789`).
- **At OAuth callback**: From Google userinfo we have `id` (sub). Use the same format: `"google:" + userinfo["id"]`.
- **Canonical form**: One string, e.g. `provider + ":" + provider_user_id`. No need to normalize case for opaque IDs.
- **Hash**: `identity_hash = HMAC-SHA256(pepper, "oauth:" + provider + ":" + provider_user_id)`.

Today, **Google `provider_user_id` is not stored** when linking (see `add_user_auth_provider(user_id, "google")` with no third argument in `oauth_service.py`). So:

- **Short term**: Cooldown by **email hash only** is enough: same email cannot re-register until the cooldown ends (password or Google).
- **Medium term**: Start storing Google’s `userinfo["id"]` in `UserAuthProvider.provider_user_id` when creating/linking the Google provider. Then at deletion we can also add an OAuth identity hash; that applies the cooldown to the same Google account even in edge cases.

Recommendation: implement **email-hash cooldown first**; add **OAuth identity hashes** once `provider_user_id` is reliably stored for Google.

---

## 4. Hashing: Pepper, Not Salt

- **Use a server-side secret (pepper)** in the HMAC so that the stored hash is not guessable from the raw identity and so the same identity always yields the same hash.
- **Do not use a per-row random salt**: that would require storing the salt and would prevent us from doing a lookup when a user tries to sign up.

Suggested implementation:

- **Pepper**: Dedicated secret from config, e.g. `DELETED_IDENTITY_PEPPER`, or a derivative of `JWT_SECRET` (e.g. `HMAC-SHA256(JWT_SECRET, "deleted_identity_cooldown")`) so we don’t add another secret if not desired.
- **Algorithm**: e.g. `HMAC-SHA256(pepper, canonical_identity_string)`.
- **Storage**: Store only the **hex or base64** of the hash (e.g. 64-char hex). No PII.

---

## 5. Cooldown Duration

- **Config**: e.g. `DELETED_ACCOUNT_COOLDOWN_DAYS` (integer, default 30 or 90). Applied from the moment the account is deleted.
- **Behaviour**: Re-registration with the same identity is blocked until `cooldown_ends_at` has passed. After that, the user may sign up again; no manual “unblock” required.

---

## 6. Schema

New table, e.g. `deleted_account_cooldown`:

| Column             | Type      | Description                                                                 |
|--------------------|-----------|-----------------------------------------------------------------------------|
| `id`               | UUID (PK) | Primary key.                                                               |
| `identity_hash`    | String    | HMAC hash (e.g. hex), indexed. Same identity may appear again after cooldown, so unique only per active cooldown (see below). |
| `cooldown_ends_at` | Timestamp | When the cooldown expires (UTC). Re-registration is blocked while `NOW() < cooldown_ends_at`. |
| `created_at`       | Timestamp | When the identity was added (audit).                                       |

- **Lookup**: On signup, check `WHERE identity_hash = ? AND cooldown_ends_at > NOW()`. If a row exists, reject and show `cooldown_ends_at` in the message.
- **Re-deletion**: If the same identity deletes again later, insert a **new** row (new `cooldown_ends_at`). So we allow multiple rows per hash over time; we only care about “is there an active cooldown?”. Optionally add a unique constraint on `(identity_hash)` and use `ON CONFLICT (identity_hash) DO UPDATE SET cooldown_ends_at = EXCLUDED.cooldown_ends_at, created_at = EXCLUDED.created_at` so each identity has at most one row and the cooldown resets on each deletion — **recommended** so the table stays small and the rule is “each new deletion starts a fresh cooldown”.
- No columns for email, provider_user_id, or any PII.

Optional: `identity_type` (`'email'` | `'oauth'`) for analytics (still no PII).

**Cleanup**: Optionally run a periodic job to `DELETE FROM deleted_account_cooldown WHERE cooldown_ends_at < NOW()` to keep the table small. Expired rows can also be ignored at read time and left for audit.

---

## 7. Flow Summary

### 7.1 On account deletion (before anonymizing)

1. Load user and auth providers (with current email and, when available, `provider_user_id`).
2. Compute `cooldown_ends_at = now + timedelta(days=DELETED_ACCOUNT_COOLDOWN_DAYS)`.
3. **Email**: `normalized = normalize_email(user.email)` → `h = hash_identity("email", normalized)` → insert or upsert: `INSERT INTO deleted_account_cooldown (identity_hash, cooldown_ends_at, created_at) VALUES (h, cooldown_ends_at, now) ON CONFLICT (identity_hash) DO UPDATE SET cooldown_ends_at = EXCLUDED.cooldown_ends_at, created_at = EXCLUDED.created_at`.
4. **OAuth** (when implemented): For each `UserAuthProvider` with `provider_user_id`, same pattern with `h = hash_identity("oauth", provider + ":" + provider_user_id)`.
5. Then run existing logic: cancel Stripe, deactivate workflows, anonymize user, set `deleted_at`. Optionally clear `provider_user_id` on auth provider rows for extra privacy.

### 7.2 On email registration

1. `normalized = normalize_email(request.email)`.
2. `h = hash_identity("email", normalized)`.
3. Row = `SELECT identity_hash, cooldown_ends_at FROM deleted_account_cooldown WHERE identity_hash = h AND cooldown_ends_at > NOW()`.
4. If row exists → return **403** (or **400**) with a message that includes the cooldown end date, e.g.  
   *“You recently deleted an account linked to this email. You cannot re-register until [cooldown_ends_at date]. If you believe this is an error, contact support.”*
5. Otherwise allow registration to proceed.

### 7.3 On OAuth (e.g. Google) sign-in

1. Get email and (when available) `userinfo["id"]` from Google.
2. **Email**: Same as above; if email hash has an active cooldown → reject with the same message (include `cooldown_ends_at`).
3. **OAuth** (when implemented): `h = hash_identity("oauth", "google:" + userinfo["id"])`; if that hash has an active cooldown → reject.

Rejection should happen **before** creating a new user or logging in.

---

## 8. Edge Cases & Privacy

- **Same person, multiple identities**: If a user had both password (email) and Google linked, we store both email hash and (when implemented) Google identity hash. Either signup path is subject to the cooldown; no need to link the two in the DB.
- **No PII retained**: Only hashes, `cooldown_ends_at`, and `created_at`. With a strong pepper, hashes are not reversible. Complies with “we do not maintain the actual data of deleted users.”
- **Existing deleted users**: For accounts already deleted before this feature, we never stored cooldown rows. They can re-register until we deploy; after deployment only **new** deletions get a cooldown.
- **Support / appeals**: If someone legitimately needs to re-register before the cooldown ends (e.g. mistaken deletion), support can delete the row for that identity (they would need the user to provide the email or OAuth identity; support hashes it with the same pepper and deletes the matching row) or temporarily set `cooldown_ends_at` to the past.
- **Re-deletion**: If a user deletes again after the cooldown and re-registering, upsert gives them a **new** cooldown from the latest deletion date.

---

## 9. Implementation Checklist

1. **Config**: Add `DELETED_IDENTITY_PEPPER` (or derive from `JWT_SECRET`) and `DELETED_ACCOUNT_COOLDOWN_DAYS` (e.g. 30). Add helper `hash_deleted_identity(identity_type, value)` using HMAC-SHA256.
2. **Migration**: Create table `deleted_account_cooldown` with `id`, `identity_hash` (unique), `cooldown_ends_at`, `created_at`.
3. **Deletion path**: In `account_deletion_service`, **before** calling anonymize/soft-delete:
   - Load user + auth providers.
   - Compute `cooldown_ends_at = now + cooldown_days`.
   - Insert or upsert email hash (and, when available, OAuth hashes) into `deleted_account_cooldown`.
4. **Registration**: In `auth_service.register`, before `create_user`, check for active cooldown (hash + `cooldown_ends_at > NOW()`) → reject with message that includes the cooldown end date.
5. **OAuth**: In `_create_or_get_google_user` (or right before it in the callback), check email hash (and later OAuth hash) for active cooldown → reject with same message.
6. **Optional**: Populate `provider_user_id` for Google when linking so future deletions can also store OAuth identity hashes.
7. **Optional**: Clear `provider_user_id` on auth provider rows when deleting the account, for extra privacy.
8. **Optional**: Periodic job to delete rows where `cooldown_ends_at < NOW()`.

---

## 10. Summary

| Goal                          | Approach                                                                 |
|-------------------------------|--------------------------------------------------------------------------|
| Prevent re-registration abuse | Cooldown: same identity cannot re-register for N days after deletion.   |
| Don’t keep deleted user data | Store only HMAC hashes (with pepper) + cooldown end time; no PII.       |
| Same email / same Google      | Hash email; optionally hash OAuth provider+provider_id.                  |
| After cooldown                | User may sign up again; no permanent ban.                                |
| Reversible?                   | No. Hash + pepper is one-way; only cooldown end time is stored.         |

This gives a privacy-preserving **cooldown** that limits “create → delete → create again” abuse while allowing re-registration after the waiting period.
