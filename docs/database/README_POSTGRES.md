# PostgreSQL Migration - Quick Start

The backend has been migrated from SQLite to PostgreSQL for better concurrency, scalability, and production readiness.

## Quick Setup

1. **Start PostgreSQL (Docker)**:
   ```bash
   cd api-server
   docker-compose up -d
   ```

2. **Set environment variable** (or use default):
   ```bash
   export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/comfyrunner"
   ```
   
   Or add to `.env`:
   ```
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/comfyrunner
   ```

3. **Run initial migration**:
   ```bash
   cd api-server
   alembic upgrade head
   ```

4. **Start the server**:
   ```bash
   python run.py
   ```

## Key Features

- ✅ Atomic usage tracking (no race conditions)
- ✅ Connection pooling (handles concurrent users)
- ✅ UTC timestamps everywhere
- ✅ Proper indexes and foreign keys
- ✅ Alembic migrations for schema versioning

See `DATABASE_MIGRATION.md` for detailed documentation.

