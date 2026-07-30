# Authentication Architecture

## Overview

This document describes the authentication architecture ensuring web and desktop apps are separate clients with independent JWTs.

## Core Principles

1. **Web app and Desktop app are SEPARATE clients**
   - Each client maintains its own session
   - Each client must login independently
   - No shared state between clients

2. **Each client MUST obtain its own JWT by logging in independently**
   - Web app: Login via `/auth/login` or Google OAuth → Gets its own JWT
   - Desktop app: Login via `/auth/login` or Google OAuth → Gets its own JWT
   - Each login creates a NEW token, even for the same user

3. **JWTs MUST NEVER be shared between clients**
   - Web app tokens should never be used in desktop app
   - Desktop app tokens should never be used in web app
   - Tokens are client-specific and should not be transferred

4. **Backend identifies users via user_id inside JWT**
   - JWT contains: `{"sub": user_id, "exp": expiration_timestamp}`
   - `user_id` is stored in the `"sub"` (subject) claim
   - Backend extracts `user_id` from JWT for all authorization checks

5. **Subscription and usage limits are enforced per user_id, not per token**
   - Limits apply to the user account, not individual tokens
   - Multiple clients (web/desktop) for the same user share limits
   - All limit checks use `user_id` extracted from JWT

## Token Structure

```json
{
  "sub": "user-uuid-here",
  "exp": 1234567890
}
```

- `sub`: User ID (used for all authorization and limit checks)
- `exp`: Expiration timestamp

## Authentication Flow

### Web App Login
1. User submits credentials → `/auth/login`
2. Backend validates credentials
3. Backend creates NEW JWT: `create_access_token(data={"sub": user_id})`
4. Web app stores token in localStorage
5. Web app uses token for all API requests

### Desktop App Login
1. User submits credentials → `/auth/login`
2. Backend validates credentials
3. Backend creates NEW JWT: `create_access_token(data={"sub": user_id})`
4. Desktop app stores token securely
5. Desktop app uses token for all API requests

### Google OAuth (Both Clients)
1. Client initiates OAuth → `/auth/google/login`
2. User authenticates with Google
3. Backend creates/gets user
4. Backend creates NEW JWT: `create_access_token(data={"sub": user_id})`
5. Client receives token and stores it

## Authorization Flow

### Request Flow
1. Client sends request with JWT in `Authorization: Bearer <token>` header
2. Backend calls `get_current_user()` dependency
3. `get_current_user()` extracts `user_id` from JWT `"sub"` claim
4. Backend looks up user in database
5. Backend uses `user_id` for all authorization checks

### Subscription/Usage Checks
1. Extract `user_id` from JWT: `user_id = current_user["id"]`
2. Check subscription: `check_user_can_execute(user_id)`
3. Check usage limits: `try_execute_and_increment(user_id)`
4. All checks use `user_id`, not token

## Important Notes

### Token Generation
- **Each login creates a NEW token**, even for the same user
- Tokens are unique per client session
- Tokens should never be reused or shared

### Limit Enforcement
- Limits are enforced **per user_id**, not per token
- If a user has both web and desktop apps logged in:
  - Both apps share the same usage limits
  - Both apps share the same subscription
  - Limits apply to the user account, not individual tokens

### Security
- Tokens are validated on every request
- Invalid/expired tokens are rejected
- User must re-login if token expires
- No token sharing is allowed

## Code References

### Token Creation
- `api-server/app/auth.py::create_access_token()` - Creates JWT with user_id in "sub" claim

### Token Validation
- `api-server/app/auth.py::get_current_user()` - Extracts user_id from JWT "sub" claim

### Limit Enforcement
- `api-server/app/database.py::check_user_can_execute(user_id)` - Checks limits per user_id
- `api-server/app/database.py::try_execute_and_increment(user_id)` - Increments usage per user_id
- `api-server/app/subscription.py::check_subscription_required()` - Uses user_id from JWT

## Example: Same User, Two Clients

User logs in on:
1. **Web app** → Gets token `web_token_123` with `{"sub": "user-abc"}`
2. **Desktop app** → Gets token `desktop_token_456` with `{"sub": "user-abc"}`

Both tokens:
- Have different values (separate tokens)
- Contain the same `user_id` ("user-abc")
- Share the same subscription and usage limits
- Should never be shared between clients

When making API requests:
- Web app uses `web_token_123` → Backend extracts `user_id = "user-abc"` → Checks limits for "user-abc"
- Desktop app uses `desktop_token_456` → Backend extracts `user_id = "user-abc"` → Checks limits for "user-abc"

Both apps share limits because they use the same `user_id`.
