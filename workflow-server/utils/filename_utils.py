"""
Filename generation for stored workflows (unique per user).
"""

import re
from typing import Optional

from config.settings import USE_SQLITE_STORAGE

if USE_SQLITE_STORAGE:
    from db.connection import get_connection


def sanitize_workflow_filename(name: str, max_len: int = 80) -> str:
    """
    Sanitize a workflow name into a filesystem-safe stem (no extension).
    Example: "My Video Workflow" -> "my-video-workflow"
    """
    if not name or not isinstance(name, str):
        return "workflow"
    s = name.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    if not s:
        return "workflow"
    return s[:max_len] if len(s) > max_len else s


def _filename_exists_db(user_id: str, filename: str, exclude_workflow_id: Optional[str] = None) -> bool:
    conn = get_connection()
    try:
        if exclude_workflow_id:
            cur = conn.execute(
                "SELECT 1 FROM workflows WHERE user_id = ? AND filename = ? AND id != ? LIMIT 1",
                (user_id, filename, exclude_workflow_id),
            )
        else:
            cur = conn.execute(
                "SELECT 1 FROM workflows WHERE user_id = ? AND filename = ? LIMIT 1",
                (user_id, filename),
            )
        return cur.fetchone() is not None
    finally:
        conn.close()


def generate_unique_filename(user_id: str, base_name: str, exclude_workflow_id: Optional[str] = None) -> str:
    """
    Generate a filename (e.g. "my-workflow.json") unique for user_id.
    Uses base_name (sanitized) and appends "-1", "-2", ... if needed.
    When exclude_workflow_id is set, we ignore that workflow's current filename when checking (for renames).
    """
    stem = sanitize_workflow_filename(base_name) or "workflow"
    base = f"{stem}.json"
    if not USE_SQLITE_STORAGE:
        return base
    if not _filename_exists_db(user_id, base, exclude_workflow_id):
        return base
    for i in range(1, 10_000):
        candidate = f"{stem}-{i}.json"
        if not _filename_exists_db(user_id, candidate, exclude_workflow_id):
            return candidate
    return f"{stem}-{hash(base_name) % 10000}.json"
