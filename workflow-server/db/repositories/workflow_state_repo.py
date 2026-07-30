"""
Workflow state repository (SQLite).
"""

from __future__ import annotations

import json
from typing import Any

from db.connection import get_connection
from db.repositories.workflow_repo import ensure_user_db


def _row_to_state(row: Any) -> dict:
    return {
        "isActive": bool(row["is_active"]),
        "isRunning": bool(row["is_running"]),
        "lastExecutionTime": row["last_execution_time"],
        "nextExecutionTime": row["next_execution_time"],
        "lastPromptId": row["last_prompt_id"],
        "executionCount": row["execution_count"] or 0,
        "executionPhase": row["execution_phase"],
        "executionProgress": row["execution_progress"] or 0,
        "cancelled": bool(row["cancelled"]),
        "lastExecutionError": row["last_execution_error"],
        "lastExecutionErrorAt": row["last_execution_error_at"],
        "lastExecutionIsComfyUIOffline": bool(row["last_execution_is_comfyui_offline"]),
        "youtubeUploadStatus": row["youtube_upload_status"],
        "youtubeUploadError": row["youtube_upload_error"],
        "youtubeVideoUrl": row["youtube_video_url"],
        "youtubeUploadedAt": row["youtube_uploaded_at"],
    }


def get_workflow_state_db(user_id: str, workflow_id: str) -> dict:
    """Get state for a workflow. Inserts default row if missing."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT workflow_id, user_id, is_active, is_running, last_execution_time, "
            "next_execution_time, last_prompt_id, execution_count, execution_phase, "
            "execution_progress, cancelled, last_execution_error, last_execution_error_at, "
            "last_execution_is_comfyui_offline, youtube_upload_status, youtube_upload_error, "
            "youtube_video_url, youtube_uploaded_at FROM workflow_states WHERE workflow_id = ?",
            (workflow_id,),
        )
        row = cur.fetchone()
        if row:
            return _row_to_state(row)
        conn.execute(
            "INSERT INTO workflow_states (workflow_id, user_id, updated_at) VALUES (?, ?, datetime('now'))",
            (workflow_id, user_id),
        )
        conn.commit()
        return {
            "isActive": False,
            "isRunning": False,
            "lastExecutionTime": None,
            "nextExecutionTime": None,
            "lastPromptId": None,
            "executionCount": 0,
            "executionPhase": None,
            "executionProgress": 0,
            "cancelled": False,
            "lastExecutionError": None,
            "lastExecutionErrorAt": None,
            "lastExecutionIsComfyUIOffline": False,
            "youtubeUploadStatus": None,
            "youtubeUploadError": None,
            "youtubeVideoUrl": None,
            "youtubeUploadedAt": None,
        }
    finally:
        conn.close()


def update_workflow_state_db(user_id: str, workflow_id: str, updates: dict) -> dict:
    """Update state for a workflow. Ensures row exists first."""
    state = get_workflow_state_db(user_id, workflow_id)
    conn = get_connection()
    try:
        mapping = {
            "isActive": "is_active",
            "isRunning": "is_running",
            "lastExecutionTime": "last_execution_time",
            "nextExecutionTime": "next_execution_time",
            "lastPromptId": "last_prompt_id",
            "executionCount": "execution_count",
            "executionPhase": "execution_phase",
            "executionProgress": "execution_progress",
            "cancelled": "cancelled",
            "lastExecutionError": "last_execution_error",
            "lastExecutionErrorAt": "last_execution_error_at",
            "lastExecutionIsComfyUIOffline": "last_execution_is_comfyui_offline",
            "youtubeUploadStatus": "youtube_upload_status",
            "youtubeUploadError": "youtube_upload_error",
            "youtubeVideoUrl": "youtube_video_url",
            "youtubeUploadedAt": "youtube_uploaded_at",
        }
        set_parts = ["updated_at = datetime('now')"]
        args = []
        for k, v in updates.items():
            col = mapping.get(k)
            if col is None:
                continue
            set_parts.append(f"{col} = ?")
            if isinstance(v, bool):
                args.append(1 if v else 0)
            else:
                args.append(v)
        args.extend([workflow_id, user_id])
        conn.execute(
            "UPDATE workflow_states SET " + ", ".join(set_parts) + " WHERE workflow_id = ? AND user_id = ?",
            args,
        )
        conn.commit()
        state.update(updates)
        return state
    finally:
        conn.close()


def get_all_workflow_states_db(user_id: str) -> dict[str, dict]:
    """Get all workflow states for a user. Returns {workflow_id: state}."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT workflow_id, is_active, is_running, last_execution_time, next_execution_time, "
            "last_prompt_id, execution_count, execution_phase, execution_progress, cancelled, "
            "last_execution_error, last_execution_error_at, last_execution_is_comfyui_offline, "
            "youtube_upload_status, youtube_upload_error, youtube_video_url, youtube_uploaded_at "
            "FROM workflow_states WHERE user_id = ?",
            (user_id,),
        )
        out = {}
        for row in cur.fetchall():
            wf_id = row["workflow_id"]
            out[wf_id] = _row_to_state(row)
        return out
    finally:
        conn.close()


def get_user_ids_with_state_db() -> list[str]:
    """Return all user_ids that have at least one workflow state (for scheduler)."""
    conn = get_connection()
    try:
        cur = conn.execute("SELECT DISTINCT user_id FROM workflow_states")
        return [r["user_id"] for r in cur.fetchall()]
    finally:
        conn.close()


def get_user_id_for_workflow_db(workflow_id: str) -> str | None:
    """Return user_id for a workflow_id (for scheduler get_state/update_state)."""
    conn = get_connection()
    try:
        cur = conn.execute("SELECT user_id FROM workflow_states WHERE workflow_id = ?", (workflow_id,))
        row = cur.fetchone()
        return row["user_id"] if row else None
    finally:
        conn.close()
