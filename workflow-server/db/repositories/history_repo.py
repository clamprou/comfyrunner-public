"""
Generation history repository (SQLite).
"""

from __future__ import annotations

import json
from typing import Any, Optional

from db.connection import get_connection


def get_history_db(user_id: Optional[str] = None) -> list:
    """Get generation history. Optionally filter by user_id."""
    conn = get_connection()
    try:
        if user_id is not None:
            cur = conn.execute(
                "SELECT item_json FROM generation_history WHERE user_id = ? ORDER BY id DESC",
                (user_id,),
            )
        else:
            cur = conn.execute(
                "SELECT item_json FROM generation_history ORDER BY id DESC",
            )
        return [json.loads(r["item_json"]) for r in cur.fetchall()]
    finally:
        conn.close()


def append_history_db(item: dict, user_id: Optional[str] = None) -> None:
    """Append item to generation history."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO generation_history (user_id, item_json, created_at) VALUES (?, ?, datetime('now'))",
            (user_id, json.dumps(item)),
        )
        conn.commit()
    finally:
        conn.close()
