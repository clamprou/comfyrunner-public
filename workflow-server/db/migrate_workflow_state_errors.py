"""
Add last execution error columns to workflow_states (SQLite).
Idempotent: skips columns that already exist.
"""

from __future__ import annotations

import logging

from config.settings import USE_SQLITE_STORAGE
from db.connection import get_connection

logger = logging.getLogger(__name__)


def migrate_workflow_state_error_columns() -> None:
    if not USE_SQLITE_STORAGE:
        return
    conn = get_connection()
    try:
        cur = conn.execute("PRAGMA table_info(workflow_states)")
        cols = {row[1] for row in cur.fetchall()}
        alters = []
        if "last_execution_error" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN last_execution_error TEXT")
        if "last_execution_error_at" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN last_execution_error_at TEXT")
        if "last_execution_is_comfyui_offline" not in cols:
            alters.append(
                "ALTER TABLE workflow_states ADD COLUMN last_execution_is_comfyui_offline INTEGER NOT NULL DEFAULT 0"
            )
        if "youtube_upload_status" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN youtube_upload_status TEXT")
        if "youtube_upload_error" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN youtube_upload_error TEXT")
        if "youtube_video_url" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN youtube_video_url TEXT")
        if "youtube_uploaded_at" not in cols:
            alters.append("ALTER TABLE workflow_states ADD COLUMN youtube_uploaded_at TEXT")
        for sql in alters:
            conn.execute(sql)
        if alters:
            conn.commit()
            logger.info("workflow_states: added error tracking columns (%d)", len(alters))
    finally:
        conn.close()
