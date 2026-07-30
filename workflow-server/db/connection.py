"""
SQLite connection and initialization.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional

from config.settings import USE_SQLITE_STORAGE, WORKFLOW_DB_PATH
from db.schema import SCHEMA_SQL

logger = logging.getLogger(__name__)


def get_connection() -> sqlite3.Connection:
    """Return a connection to the workflow SQLite DB. Caller must close it."""
    path = Path(WORKFLOW_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(conn: Optional[sqlite3.Connection] = None) -> None:
    """
    Create schema and seed global user '' if missing.
    Idempotent.
    """
    own = conn is None
    if own:
        conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            "INSERT OR IGNORE INTO users (id, created_at, updated_at) VALUES (?, datetime('now'), datetime('now'))",
            ("",),
        )
        conn.commit()
    finally:
        if own:
            conn.close()


def ensure_db_initialized() -> None:
    """Ensure DB exists and schema is applied. Call at startup when USE_SQLITE_STORAGE."""
    init_db()
    try:
        from db.migrate_prompt_history_fk import migrate_prompt_history_drop_workflow_fk
        migrate_prompt_history_drop_workflow_fk()
    except Exception as e:
        logger.warning("prompt_history FK migration: %s", e)
    try:
        from db.migrate_workflow_state_errors import migrate_workflow_state_error_columns
        migrate_workflow_state_error_columns()
    except Exception as e:
        logger.warning("workflow_states error columns migration: %s", e)
    try:
        from db.migrate_prompt_history_execution_meta import (
            migrate_prompt_history_execution_meta_columns,
        )
        migrate_prompt_history_execution_meta_columns()
    except Exception as e:
        logger.warning("prompt_history execution meta migration: %s", e)
    if USE_SQLITE_STORAGE:
        try:
            from db.repositories.prompt_history_repo import (
                enforce_prompt_history_storage_cap_globally_db,
            )
            enforce_prompt_history_storage_cap_globally_db()
        except Exception as e:
            logger.warning("enforce prompt_history storage cap: %s", e)
