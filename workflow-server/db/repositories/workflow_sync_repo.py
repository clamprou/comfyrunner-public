"""
Workflow sync repository (Phase 4). Persists synced workflow list per user.
"""

from __future__ import annotations

import json
from typing import List

from db.connection import get_connection
from db.repositories.workflow_repo import ensure_user_db


def get_workflow_sync_db(user_id: str) -> List[dict]:
    """Get synced workflows for user. Returns [] if none."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT data_json FROM workflow_sync WHERE user_id = ?",
            (user_id,),
        )
        row = cur.fetchone()
        if not row:
            return []
        return json.loads(row["data_json"] or "[]")
    finally:
        conn.close()


def set_workflow_sync_db(user_id: str, workflows: List[dict]) -> None:
    """Persist synced workflows for user."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO workflow_sync (user_id, data_json, updated_at)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT (user_id) DO UPDATE SET
                data_json = excluded.data_json,
                updated_at = datetime('now')
            """,
            (user_id, json.dumps(workflows)),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_workflow_sync_db() -> dict:
    """Get all workflow_sync rows. Returns {user_id: [workflows]}."""
    conn = get_connection()
    try:
        cur = conn.execute("SELECT user_id, data_json FROM workflow_sync")
        out = {}
        for row in cur.fetchall():
            out[row["user_id"]] = json.loads(row["data_json"] or "[]")
        return out
    finally:
        conn.close()
