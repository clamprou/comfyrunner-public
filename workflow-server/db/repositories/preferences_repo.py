"""
Preferences repository (SQLite).
Uses user_id = '' for global preferences.
"""

from __future__ import annotations

import json
from typing import Any

from db.connection import get_connection
from db.repositories.workflow_repo import ensure_user_db


def get_preferences_db(user_id: str = "") -> dict:
    """Get preferences for user_id. Use '' for global."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT preferences_json FROM preferences WHERE user_id = ?",
            (user_id,),
        )
        row = cur.fetchone()
        if not row:
            return {}
        return json.loads(row["preferences_json"] or "{}")
    finally:
        conn.close()


def set_preferences_db(user_id: str, preferences: dict) -> None:
    """Set preferences for user_id. Use '' for global."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO preferences (user_id, preferences_json, updated_at)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT (user_id) DO UPDATE SET
                preferences_json = excluded.preferences_json,
                updated_at = datetime('now')
            """,
            (user_id, json.dumps(preferences)),
        )
        conn.commit()
    finally:
        conn.close()
