# Supabase IPv4 vs IPv6 Configuration

## Current Behavior

**By default, Supabase uses IPv6 for direct database connections.** However, your system's network stack will try both IPv4 and IPv6 when connecting to a hostname.

From your error logs, we can see it's trying IPv4 addresses:
- `104.18.38.10` (IPv4)
- `172.64.149.246` (IPv4)

This suggests your system is preferring IPv4, or IPv6 connectivity is not available.

## How to Check Your IP Version Support

### Check if you have IPv6 connectivity:

```bash
# Test IPv6 connectivity
curl -6 https://ifconfig.co/ip

# If this returns an IPv6 address, you have IPv6 support
# If it fails or times out, you're IPv4-only
```

### Check what IP version your connection is using:

The error messages show which IP addresses are being tried. If you see IPv4 addresses, your system is using IPv4.

## Solutions for Connection Issues

### Option 1: Use Supabase Connection Pooler (Port 6543) - Recommended

The connection pooler handles IP version automatically and is more reliable:

```bash
DATABASE_URL=postgresql://postgres:password@db.project.supabase.co:6543/postgres?sslmode=require
```

**This is the easiest solution** and works with both IPv4 and IPv6.

### Option 2: Use Supabase IPv4 Add-On

If you need direct connections (port 5432) and only have IPv4:

1. Go to Supabase Dashboard → Project Settings → Add-ons
2. Enable **IPv4 Address** add-on
3. This provides a dedicated IPv4 address for your database
4. Use the IPv4 connection string provided

### Option 3: Force IPv4 in Connection (Advanced)

If you need to force IPv4, you can modify the connection string to use the IPv4 address directly. However, this is not recommended as IP addresses can change.

### Option 4: Configure System Network Preferences

On Windows, you can configure IPv6/IPv4 preferences, but this affects your entire system and is not recommended just for database connections.

## What We're Currently Using

Based on your error logs, **your system is trying to use IPv4** (addresses like `104.18.38.10`). The connection timeout suggests:

1. **Network/Firewall blocking** - Most likely cause
2. **IP allowlist not configured** - If using port 5432
3. **IPv6/IPv4 mismatch** - Less likely, but possible

## Recommended Solution

**Use port 6543 (connection pooler)** - This handles IP version automatically and doesn't require IP allowlist configuration:

```bash
# In your .env file
DATABASE_URL=postgresql://postgres:your_password@db.your_project_ref.supabase.co:6543/postgres?sslmode=require
```

## Testing IP Version

To see what IP version is actually being used, you can check the connection:

```python
import socket
hostname = "db.your_project_ref.supabase.co"
# Get all IP addresses
ipv4_addresses = socket.getaddrinfo(hostname, 6543, socket.AF_INET)
ipv6_addresses = socket.getaddrinfo(hostname, 6543, socket.AF_INET6)
print(f"IPv4: {ipv4_addresses}")
print(f"IPv6: {ipv6_addresses}")
```

## Summary

- **Supabase defaults to IPv6** for direct connections
- **Your system is trying IPv4** (based on error logs)
- **Port 6543 (pooler) handles both** automatically - use this!
- **Port 5432 (direct) may require IPv4 add-on** if you only have IPv4

**Best practice:** Use port 6543 connection pooler - it's more reliable and handles IP version automatically.
