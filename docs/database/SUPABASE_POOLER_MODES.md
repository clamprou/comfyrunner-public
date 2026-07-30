# Supabase Connection Pooler Modes: Session vs Transaction

## Quick Answer

**For your FastAPI application, use Transaction Mode (port 6543).**

## Transaction Mode (Port 6543) - Recommended ✅

**Best for:**
- FastAPI applications (like yours)
- Serverless functions
- Applications that open/close connections per request
- High-concurrency scenarios
- Request-based architectures

**How it works:**
- Connections are assigned to clients **only for the duration of a transaction**
- After transaction completes, connection is returned to the pool
- More efficient resource usage
- Better for applications with many short-lived connections

**Your application uses this pattern:**
```python
@contextmanager
def get_db_session():
    session = SessionLocal()  # Open connection
    try:
        yield session
        session.commit()       # Transaction completes
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()        # Connection returned to pool
```

This matches Transaction Mode perfectly!

**Connection String:**
```
postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require
```

## Session Mode (Port 5432) - Not Recommended for Your App

**Best for:**
- Traditional backend servers
- Applications with long-lived database sessions
- When you need prepared statements across multiple operations
- Persistent connections that stay open

**How it works:**
- Each client maintains a **dedicated connection for the duration of its session**
- Connection stays open until explicitly closed
- Supports prepared statements
- Requires IP allowlist configuration

**Why not for your app:**
- Your app uses context managers that close connections after each request
- You don't need long-lived sessions
- Transaction Mode is more efficient for your use case

**Connection String:**
```
postgresql://postgres:password@db.project.supabase.co:5432/postgres?sslmode=require
```

## Comparison

| Feature | Transaction Mode (6543) | Session Mode (5432) |
|---------|------------------------|---------------------|
| **Port** | 6543 | 5432 |
| **Connection Duration** | Per transaction | Per session |
| **IP Allowlist** | Not needed | Required |
| **Best For** | FastAPI, serverless | Traditional backends |
| **Prepared Statements** | Not supported* | Supported |
| **Resource Efficiency** | High | Lower |
| **Concurrency** | Excellent | Good |

*Note: SQLAlchemy handles prepared statements internally, so this isn't an issue for your app.

## Important Note

As of February 2025, Supabase deprecated Session Mode on port 6543. Port 6543 now only supports Transaction Mode. If you need Session Mode, you must use port 5432 (direct connection).

## Recommendation for Your Application

**Use Transaction Mode (port 6543)** because:

1. ✅ Your FastAPI app uses request-based connections
2. ✅ Each request opens/closes a session (context manager pattern)
3. ✅ Transactions are short-lived (perfect for Transaction Mode)
4. ✅ No IP allowlist needed
5. ✅ Better for production/high-concurrency scenarios
6. ✅ More efficient resource usage

## Setup

Just use port 6543 in your connection string:

```bash
# In your .env file
DATABASE_URL=postgresql://postgres:your_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

That's it! Transaction Mode is the default and recommended mode for port 6543.

## When to Use Session Mode

Only use Session Mode (port 5432) if you:
- Need prepared statements across multiple operations
- Have a traditional backend with persistent connections
- Require session-level features
- Are okay with managing IP allowlists

For most modern applications (including yours), Transaction Mode is the better choice.
