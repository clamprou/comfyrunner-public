# Alembic Usage Guide

## What is Alembic?

Alembic is a database migration tool for SQLAlchemy. It helps you:
- Track database schema changes over time
- Apply migrations to create/update database tables
- Rollback changes if needed
- Keep your database schema in sync across different environments

## Running Alembic Commands on Windows

Since `alembic` might not be in your PATH, use it as a Python module:

```bash
python -m alembic <command>
```

Instead of:
```bash
alembic <command>  # This might not work on Windows
```

## Common Commands

### Check Alembic version
```bash
python -m alembic --version
```

### Create a new migration (after model changes)
```bash
python -m alembic revision --autogenerate -m "Description of changes"
```

### Apply all pending migrations
```bash
python -m alembic upgrade head
```

### Check current database version
```bash
python -m alembic current
```

### Rollback one migration
```bash
python -m alembic downgrade -1
```

### View migration history
```bash
python -m alembic history
```

### Rollback to a specific version
```bash
python -m alembic downgrade <revision_id>
```

## Workflow

1. **Make changes to models** in `app/db_models.py`
2. **Generate migration**: `python -m alembic revision --autogenerate -m "Description"`
3. **Review the migration file** in `alembic/versions/`
4. **Apply migration**: `python -m alembic upgrade head`

## Important Notes

- Always review auto-generated migrations before applying
- Never edit existing migration files that have been applied
- Keep migrations small and focused on one change
- Test migrations in development before applying to production

