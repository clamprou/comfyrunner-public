"""
Stored workflows metadata repository (SQLite).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from db.connection import get_connection


def ensure_user_db(user_id: str) -> None:
    """Insert user if not exists."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO users (id, created_at, updated_at) VALUES (?, datetime('now'), datetime('now'))",
            (user_id,),
        )
        conn.commit()
    finally:
        conn.close()


def list_workflows_db(user_id: str) -> list[dict]:
    """List stored workflows for user. Returns metadata dicts compatible with existing API."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT id, user_id, name, description, filename, original_filename, file_size, last_used, created_at "
            "FROM workflows WHERE user_id = ? ORDER BY created_at",
            (user_id,),
        )
        out = []
        for row in cur.fetchall():
            out.append({
                "id": row["id"],
                "userId": row["user_id"],
                "name": row["name"],
                "description": row["description"] or "",
                "filename": row["filename"],
                "uploadDate": row["created_at"],
                "lastUsed": row["last_used"],
                "fileSize": row["file_size"],
            })
        return out
    finally:
        conn.close()


def get_workflow_by_id_db(user_id: str, workflow_id: str) -> Optional[dict]:
    """Get workflow metadata by id. Returns None if not found."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT id, user_id, name, description, filename, original_filename, file_size, last_used, created_at "
            "FROM workflows WHERE id = ? AND user_id = ?",
            (workflow_id, user_id),
        )
        row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "userId": row["user_id"],
            "name": row["name"],
            "description": row["description"] or "",
            "filename": row["filename"],
            "uploadDate": row["created_at"],
            "lastUsed": row["last_used"],
            "fileSize": row["file_size"],
        }
    finally:
        conn.close()


def insert_workflow_db(
    workflow_id: str,
    user_id: str,
    name: str,
    description: str,
    filename: str,
    original_filename: Optional[str],
    file_size: int,
) -> dict:
    """Insert workflow metadata. Phase 1: filename = f'{workflow_id}.json'."""
    ensure_user_db(user_id)
    conn = get_connection()
    try:
        now = datetime.utcnow().isoformat() + "Z"
        conn.execute(
            "INSERT INTO workflows (id, user_id, name, description, filename, original_filename, file_size, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (workflow_id, user_id, name, description, filename, original_filename or None, file_size, now, now),
        )
        conn.commit()
        return {
            "id": workflow_id,
            "userId": user_id,
            "name": name,
            "description": description,
            "filename": filename,
            "uploadDate": now,
            "lastUsed": None,
            "fileSize": file_size,
        }
    finally:
        conn.close()


def update_workflow_metadata_db(
    user_id: str,
    workflow_id: str,
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    filename: Optional[str] = None,
) -> Optional[dict]:
    """Update name/description/filename. Returns updated metadata or None if not found.
    Caller must rename file on disk when filename changes."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "SELECT id, name, description, filename, created_at, last_used, file_size FROM workflows WHERE id = ? AND user_id = ?",
            (workflow_id, user_id),
        )
        row = cur.fetchone()
        if not row:
            return None
        n = row["name"] if name is None else name
        d = row["description"] if description is None else description
        f = row["filename"] if filename is None else filename
        if filename is not None:
            cur2 = conn.execute(
                "SELECT 1 FROM workflows WHERE user_id = ? AND filename = ? AND id != ? LIMIT 1",
                (user_id, filename, workflow_id),
            )
            if cur2.fetchone():
                raise ValueError(f"Filename already in use: {filename}")
        conn.execute(
            "UPDATE workflows SET name = ?, description = ?, filename = ?, updated_at = datetime('now') WHERE id = ? AND user_id = ?",
            (n, d, f, workflow_id, user_id),
        )
        conn.commit()
        return {
            "id": row["id"],
            "userId": user_id,
            "name": n,
            "description": d,
            "filename": f,
            "uploadDate": row["created_at"],
            "lastUsed": row["last_used"],
            "fileSize": row["file_size"],
        }
    finally:
        conn.close()


def delete_workflow_db(user_id: str, workflow_id: str) -> bool:
    """Delete workflow metadata. Returns True if deleted."""
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM workflows WHERE id = ? AND user_id = ?", (workflow_id, user_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_workflow_filename_db(user_id: str, workflow_id: str) -> Optional[str]:
    """Return filename for workflow file (e.g. '<id>.json'). None if not found."""
    conn = get_connection()
    try:
        cur = conn.execute("SELECT filename FROM workflows WHERE id = ? AND user_id = ?", (workflow_id, user_id))
        row = cur.fetchone()
        return row["filename"] if row else None
    finally:
        conn.close()


def mark_workflow_used_db(user_id: str, workflow_id: str) -> Optional[dict]:
    """Update last_used. Returns workflow metadata or None."""
    conn = get_connection()
    try:
        now = datetime.utcnow().isoformat() + "Z"
        conn.execute(
            "UPDATE workflows SET last_used = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (now, now, workflow_id, user_id),
        )
        conn.commit()
        return get_workflow_by_id_db(user_id, workflow_id)
    finally:
        conn.close()
