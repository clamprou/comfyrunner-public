# How to Use Supabase Connection Pooler

## What is the Connection Pooler?

The **connection pooler** (port 6543) uses **Transaction Mode** - Supabase's managed connection pooling service that:
- ✅ Handles IP allowlist automatically (no need to add your IP)
- ✅ Works with both IPv4 and IPv6
- ✅ More reliable than direct connections
- ✅ Better for production applications
- ✅ Handles connection management automatically
- ✅ **Transaction Mode** - Perfect for FastAPI apps that open/close connections per request

**Transaction Mode vs Session Mode:**
- **Transaction Mode (port 6543)** - Connections assigned only during transactions (best for FastAPI/serverless)
- **Session Mode (port 5432)** - Long-lived persistent connections (for traditional backends)

## Step-by-Step Setup

### Step 1: Get Your Connection String from Supabase

1. Go to [Supabase Dashboard](https://supabase.com/dashboard)
2. Select your project
3. Go to **Settings** → **Database**
4. Scroll to **Connection String** section
5. Select the **URI** tab
6. You'll see a connection string like:
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
   ```

### Step 2: Get Your Database Password

1. In the same **Settings** → **Database** page
2. Find **Database Password** section
3. If you don't know it, click **Reset Database Password**
4. Copy the password

### Step 3: Modify Connection String for Pooler

**Change the port from `5432` to `6543`** and add SSL parameter:

**Original (Direct Connection - Port 5432):**
```
postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
```

**Connection Pooler (Port 6543) - Use This:**
```
postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:6543/postgres?sslmode=require
```

**Key Changes:**
- Port: `5432` → `6543`
- Add: `?sslmode=require` at the end

### Step 4: Update Your .env File

1. Open `api-server/.env` file
2. Find or add the `DATABASE_URL` line
3. Replace it with the pooler connection string:

```bash
# Replace [YOUR-PASSWORD] with your actual password
# Replace [YOUR-PROJECT-REF] with your actual project reference

DATABASE_URL=postgresql://postgres:your_actual_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

**Example:**
```bash
DATABASE_URL=postgresql://postgres:MySecurePassword123@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

### Step 5: Restart Your Application

After updating the `.env` file:

1. Stop your application (Ctrl+C if running)
2. Start it again:
   ```bash
   python run.py
   ```

## Complete Example

Here's what a complete `.env` file might look like:

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-key-here
JWT_SECRET=your-secret-key-min-32-chars

# Supabase Database (Using Connection Pooler)
DATABASE_URL=postgresql://postgres:your_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require

# Server Configuration
HOST=127.0.0.1
PORT=8001
```

## Verification

After restarting, check your application logs. You should see:
- ✅ No connection timeout errors
- ✅ Database connections working
- ✅ OAuth login working (if testing)

If you still see connection errors, double-check:
1. Password is correct (no extra spaces)
2. Port is `6543` (not `5432`)
3. `?sslmode=require` is included
4. Project reference is correct

## Differences: Direct vs Pooler

| Feature | Direct (5432) | Transaction Pooler (6543) |
|---------|---------------|---------------------------|
| **Mode** | Session Mode | Transaction Mode |
| **IP Allowlist** | Required | Not needed |
| **IPv6 Support** | May have issues | Automatic |
| **Reliability** | Good | Better |
| **Connection Management** | Manual | Automatic |
| **Connection Duration** | Long-lived sessions | Per-transaction only |
| **Best For** | Traditional backends with persistent connections | FastAPI, serverless, request-based apps |
| **Prepared Statements** | Supported | Not supported (but SQLAlchemy handles this) |

**For your FastAPI application, Transaction Mode (port 6543) is the recommended choice** because:
- Your app opens/closes connections per request (context managers)
- Each request uses transactions (commit/rollback pattern)
- More efficient for high-concurrency scenarios
- No IP allowlist needed

## Troubleshooting

### Still Getting Connection Timeout?

1. **Verify the port is 6543:**
   ```bash
   # Check your .env file
   # Should have :6543 in the connection string
   ```

2. **Check password:**
   - No extra spaces
   - Correct password from Supabase Dashboard

3. **Verify connection string format:**
   ```bash
   # Correct format:
   postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require
   
   # Common mistakes:
   # ❌ Missing :6543 (using default 5432)
   # ❌ Missing ?sslmode=require
   # ❌ Wrong password
   ```

4. **Test with psql (optional):**
   ```bash
   psql "postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require"
   ```

## Why Use the Pooler?

The connection pooler is **recommended** because:
- No IP allowlist configuration needed
- Works immediately after setup
- More reliable for production
- Handles connection management
- Better performance for concurrent connections

**For your use case, the pooler (port 6543) is the best choice!**
