"""
Stored workflows service - workflow file storage and metadata.
Uses SQLite when USE_SQLITE_STORAGE, else JSON metadata files.
"""

import os

from config.settings import USE_SQLITE_STORAGE
from utils.json_utils import read_json, write_json
from utils.path_utils import (
    get_user_stored_workflows_dir,
    get_user_stored_workflows_metadata_path,
    get_stored_workflow_file_path_by_filename,
)

if USE_SQLITE_STORAGE:
    from db.repositories.workflow_repo import (
        ensure_user_db,
        list_workflows_db,
        get_workflow_by_id_db,
        insert_workflow_db,
        update_workflow_metadata_db,
        delete_workflow_db,
        get_workflow_filename_db,
        mark_workflow_used_db,
    )


def get_stored_workflows_metadata(user_id: str) -> dict:
    """Metadata for all stored workflows. Returns {workflows: [...]} for JSON; DB uses list_workflows_db."""
    if USE_SQLITE_STORAGE:
        workflows = list_workflows_db(user_id)
        return {"workflows": workflows}
    metadata_path = get_user_stored_workflows_metadata_path(user_id)
    return read_json(metadata_path, {"workflows": []})


def save_stored_workflows_metadata(user_id: str, metadata: dict) -> None:
    """Save metadata. Only used in JSON mode (DB writes per workflow)."""
    if USE_SQLITE_STORAGE:
        return
    metadata_path = get_user_stored_workflows_metadata_path(user_id)
    write_json(metadata_path, metadata)


def get_stored_workflow_file_path(user_id: str, workflow_id: str) -> str:
    """Path to workflow JSON file. DB: resolve filename from DB then path by filename."""
    if USE_SQLITE_STORAGE:
        filename = get_workflow_filename_db(user_id, workflow_id)
        if filename:
            return get_stored_workflow_file_path_by_filename(user_id, filename)
        user_dir = get_user_stored_workflows_dir(user_id)
        return os.path.join(user_dir, f"{workflow_id}.json")
    user_dir = get_user_stored_workflows_dir(user_id)
    return os.path.join(user_dir, f"{workflow_id}.json")


def get_workflow_filename(user_id: str, workflow_id: str):
    """Return filename for workflow (DB only). Used by stored_workflows route."""
    if not USE_SQLITE_STORAGE:
        return f"{workflow_id}.json"
    return get_workflow_filename_db(user_id, workflow_id) or f"{workflow_id}.json"


def create_stored_workflow(
    user_id: str,
    workflow_id: str,
    name: str,
    description: str,
    filename: str,
    original_filename: str | None,
    file_size: int,
) -> dict:
    """Create workflow metadata. Caller must write JSON file to get_stored_workflow_file_path(user_id, workflow_id) or by_filename."""
    if USE_SQLITE_STORAGE:
        return insert_workflow_db(
            workflow_id, user_id, name, description, filename, original_filename, file_size
        )
    from datetime import datetime

    meta = get_stored_workflows_metadata(user_id)
    now = datetime.utcnow().isoformat() + "Z"
    entry = {
        "id": workflow_id,
        "name": name,
        "description": description,
        "filename": original_filename or "workflow.json",
        "uploadDate": now,
        "lastUsed": None,
        "fileSize": file_size,
        "userId": user_id,
    }
    meta["workflows"].append(entry)
    save_stored_workflows_metadata(user_id, meta)
    return entry


def get_stored_workflow_metadata(user_id: str, workflow_id: str) -> dict | None:
    """Single workflow metadata by id."""
    if USE_SQLITE_STORAGE:
        return get_workflow_by_id_db(user_id, workflow_id)
    meta = get_stored_workflows_metadata(user_id)
    for w in meta.get("workflows", []):
        if w.get("id") == workflow_id and w.get("userId") == user_id:
            return w
    return None


def update_stored_workflow_metadata(
    user_id: str,
    workflow_id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    filename: str | None = None,
) -> dict | None:
    """Update name/description/filename. Returns updated metadata or None.
    When filename changes (DB mode), caller must rename file on disk."""
    if USE_SQLITE_STORAGE:
        return update_workflow_metadata_db(
            user_id, workflow_id, name=name, description=description, filename=filename
        )
    meta = get_stored_workflows_metadata(user_id)
    workflows = meta.get("workflows", [])
    idx = next((i for i, w in enumerate(workflows) if w.get("id") == workflow_id and w.get("userId") == user_id), None)
    if idx is None:
        return None
    if name is not None:
        workflows[idx]["name"] = name.strip()
    if description is not None:
        workflows[idx]["description"] = description.strip()
    meta["workflows"] = workflows
    save_stored_workflows_metadata(user_id, meta)
    return workflows[idx]


def delete_stored_workflow(user_id: str, workflow_id: str) -> bool:
    """Remove workflow metadata. Caller must delete JSON file."""
    if USE_SQLITE_STORAGE:
        return delete_workflow_db(user_id, workflow_id)
    meta = get_stored_workflows_metadata(user_id)
    workflows = [w for w in meta.get("workflows", []) if not (w.get("id") == workflow_id and w.get("userId") == user_id)]
    if len(workflows) == len(meta.get("workflows", [])):
        return False
    meta["workflows"] = workflows
    save_stored_workflows_metadata(user_id, meta)
    return True


def mark_stored_workflow_used(user_id: str, workflow_id: str) -> dict | None:
    """Update lastUsed. Returns metadata or None."""
    if USE_SQLITE_STORAGE:
        return mark_workflow_used_db(user_id, workflow_id)
    from datetime import datetime

    meta = get_stored_workflows_metadata(user_id)
    workflows = meta.get("workflows", [])
    idx = next((i for i, w in enumerate(workflows) if w.get("id") == workflow_id and w.get("userId") == user_id), None)
    if idx is None:
        return None
    now = datetime.utcnow().isoformat() + "Z"
    workflows[idx]["lastUsed"] = now
    meta["workflows"] = workflows
    save_stored_workflows_metadata(user_id, meta)
    return workflows[idx]
