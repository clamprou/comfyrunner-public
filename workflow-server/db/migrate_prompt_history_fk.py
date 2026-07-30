"""
Drop workflow_id FK from prompt_history (workflow_id can be cache-only, not in workflows).
Run once at startup when USE_SQLITE_STORAGE. Idempotent: skips if FK already removed.
"""

from __future__ import annotations

import logging

from config.settings import USE_SQLITE_STORAGE
from db.connection import get_connection

logger = logging.getLogger(__name__)

_PROMPT_HISTORY_NEW_SQL = """
CREATE TABLE prompt_history_new (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  workflow_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  concept TEXT,
  prompts_json TEXT NOT NULL,
  summary TEXT,
  embedding_json TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
"""


def _prompt_history_has_workflow_fk(conn) -> bool:
    cur = conn.execute("PRAGMA foreign_key_list(prompt_history)")
    for row in cur.fetchall():
        if row["table"] == "workflows" and row["from"] == "workflow_id":
            return True
    return False


def migrate_prompt_history_drop_workflow_fk() -> bool:
    """
    Recreate prompt_history without workflow_id -> workflows FK.
    Returns True if migration ran, False if skipped (already up to date).
    """
    if not USE_SQLITE_STORAGE:
        return False
    conn = get_connection()
    ran = False
    try:
        if not _prompt_history_has_workflow_fk(conn):
            return False
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.commit()
        conn.executescript(_PROMPT_HISTORY_NEW_SQL)
        conn.execute(
            """
            INSERT INTO prompt_history_new (id, workflow_id, user_id, concept, prompts_json, summary, embedding_json, created_at)
            SELECT id, workflow_id, user_id, concept, prompts_json, summary, embedding_json, created_at
            FROM prompt_history
            """
        )
        conn.execute("DROP TABLE prompt_history")
        conn.execute("ALTER TABLE prompt_history_new RENAME TO prompt_history")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_prompt_history_workflow ON prompt_history(workflow_id)")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        logger.info("Migrated prompt_history: dropped workflow_id FK")
        ran = True
    except Exception as e:
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.rollback()
        except Exception:
            pass
        logger.exception("migrate_prompt_history_drop_workflow_fk: %s", e)
        raise
    finally:
        conn.close()
    return ran
