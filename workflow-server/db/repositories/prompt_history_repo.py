"""
Prompt history repository (SQLite).
"""

from __future__ import annotations

import json
from typing import Optional

from config.settings import WORKFLOW_PROMPT_HISTORY_STORAGE_MAX
from db.connection import get_connection
from db.repositories.workflow_repo import ensure_user_db


def _row_to_entry(row) -> dict:
    prompts = json.loads(row["prompts_json"] or "[]")
    emb = row["embedding_json"]
    entry = {
        "timestamp": row["created_at"],
        "concept": row["concept"],
        "prompts": prompts,
    }
    if row["summary"]:
        entry["summary"] = row["summary"]
    if emb:
        entry["embedding"] = json.loads(emb)
    wf_kind = row["workflow_kind"]
    out_dest = row["output_destination"]
    if wf_kind:
        entry["workflow_kind"] = wf_kind
    if out_dest:
        entry["output_destination"] = out_dest
    return entry


def get_prompt_history_db(
    workflow_id: str,
    user_id: str = "",
    limit: Optional[int] = None,
    offset: int = 0,
) -> list:
    """Get prompt history for workflow. user_id optional for legacy."""
    conn = get_connection()
    try:
        if limit is not None:
            cur = conn.execute(
                """
                SELECT concept, prompts_json, summary, embedding_json, created_at,
                       workflow_kind, output_destination
                FROM prompt_history
                WHERE workflow_id = ? AND (user_id = ? OR user_id = '')
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (workflow_id, user_id, limit, offset),
            )
        else:
            cur = conn.execute(
                """
                SELECT concept, prompts_json, summary, embedding_json, created_at,
                       workflow_kind, output_destination
                FROM prompt_history
                WHERE workflow_id = ? AND (user_id = ? OR user_id = '')
                ORDER BY id DESC
                """,
                (workflow_id, user_id),
            )
        return [_row_to_entry(row) for row in cur.fetchall()]
    finally:
        conn.close()


def count_prompt_history_db(workflow_id: str, user_id: str = "") -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            """
            SELECT COUNT(*) AS n FROM prompt_history
            WHERE workflow_id = ? AND (user_id = ? OR user_id = '')
            """,
            (workflow_id, user_id),
        )
        row = cur.fetchone()
        return int(row["n"]) if row else 0
    finally:
        conn.close()


def _trim_workflow_prompt_history(
    conn, workflow_id: str, user_id: str, cap: int
) -> None:
    """Keep the `cap` newest rows (by id) for one workflow/user pair."""
    if cap < 1:
        return
    cur = conn.execute(
        "SELECT id FROM prompt_history WHERE workflow_id = ? AND user_id = ? ORDER BY id ASC",
        (workflow_id, user_id),
    )
    rows = cur.fetchall()
    if len(rows) <= cap:
        return
    to_drop = [r["id"] for r in rows[: len(rows) - cap]]
    placeholders = ",".join("?" * len(to_drop))
    conn.execute(f"DELETE FROM prompt_history WHERE id IN ({placeholders})", to_drop)


def enforce_prompt_history_storage_cap_globally_db() -> None:
    """Trim every (workflow_id, user_id) group to WORKFLOW_PROMPT_HISTORY_STORAGE_MAX (startup repair)."""
    conn = get_connection()
    try:
        cur = conn.execute("SELECT DISTINCT workflow_id, user_id FROM prompt_history")
        for row in cur.fetchall():
            _trim_workflow_prompt_history(
                conn,
                row["workflow_id"],
                row["user_id"],
                WORKFLOW_PROMPT_HISTORY_STORAGE_MAX,
            )
        conn.commit()
    finally:
        conn.close()


def save_prompt_history_db(
    workflow_id: str,
    user_id: str,
    prompts: list,
    concept: str,
    summary: Optional[str] = None,
    embedding: Optional[list] = None,
    workflow_kind: Optional[str] = None,
    output_destination: Optional[str] = None,
) -> None:
    """Append prompt history entry. Keeps newest WORKFLOW_PROMPT_HISTORY_STORAGE_MAX rows per (workflow_id, user_id)."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO prompt_history (
              workflow_id, user_id, concept, prompts_json, summary, embedding_json,
              workflow_kind, output_destination, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (
                workflow_id,
                user_id,
                concept,
                json.dumps(prompts),
                summary,
                json.dumps(embedding) if embedding else None,
                workflow_kind,
                output_destination,
            ),
        )
        _trim_workflow_prompt_history(
            conn, workflow_id, user_id, WORKFLOW_PROMPT_HISTORY_STORAGE_MAX
        )
        conn.commit()
    finally:
        conn.close()


def clear_prompt_history_db(workflow_id: str, user_id: str = "") -> None:
    """Clear prompt history for workflow."""
    conn = get_connection()
    try:
        conn.execute(
            "DELETE FROM prompt_history WHERE workflow_id = ? AND (user_id = ? OR user_id = '')",
            (workflow_id, user_id),
        )
        conn.commit()
    finally:
        conn.close()
