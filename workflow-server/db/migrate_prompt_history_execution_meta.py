"""
Add workflow_kind and output_destination to prompt_history (SQLite).
Idempotent: skips columns that already exist.
"""

from __future__ import annotations

import logging

from config.settings import USE_SQLITE_STORAGE
from db.connection import get_connection

logger = logging.getLogger(__name__)


def migrate_prompt_history_execution_meta_columns() -> None:
    if not USE_SQLITE_STORAGE:
        return
    conn = get_connection()
    try:
        cur = conn.execute("PRAGMA table_info(prompt_history)")
        cols = {row[1] for row in cur.fetchall()}
        alters = []
        if "workflow_kind" not in cols:
            alters.append("ALTER TABLE prompt_history ADD COLUMN workflow_kind TEXT")
        if "output_destination" not in cols:
            alters.append("ALTER TABLE prompt_history ADD COLUMN output_destination TEXT")
        for sql in alters:
            conn.execute(sql)
        if alters:
            conn.commit()
            logger.info("prompt_history: added execution metadata columns (%d)", len(alters))
    finally:
        conn.close()
