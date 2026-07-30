"""
Workflow state service - manages workflow execution state.
Uses SQLite when USE_SQLITE_STORAGE, else JSON files.
"""

from config.settings import USE_SQLITE_STORAGE
from utils.json_utils import read_json, write_json
from utils.path_utils import get_user_workflow_state_path

if USE_SQLITE_STORAGE:
    from db.repositories.workflow_state_repo import (
        get_workflow_state_db,
        update_workflow_state_db,
        get_all_workflow_states_db,
        get_user_ids_with_state_db,
        get_user_id_for_workflow_db,
    )


def get_workflow_state(user_id: str, workflow_id: str) -> dict:
    """Get state for a workflow. Initializes default if not exists."""
    if USE_SQLITE_STORAGE:
        return get_workflow_state_db(user_id, workflow_id)
    state_path = get_user_workflow_state_path(user_id)
    state = read_json(state_path, {})
    if workflow_id not in state:
        state[workflow_id] = {
            "isActive": False,
            "isRunning": False,
            "lastExecutionTime": None,
            "nextExecutionTime": None,
            "lastPromptId": None,
            "executionCount": 0,
            "executionPhase": None,
            "executionProgress": 0,
            "lastExecutionError": None,
            "lastExecutionErrorAt": None,
            "lastExecutionIsComfyUIOffline": False,
            "youtubeUploadStatus": None,
            "youtubeUploadError": None,
            "youtubeVideoUrl": None,
            "youtubeUploadedAt": None,
        }
        write_json(state_path, state)
    return state[workflow_id]


def update_workflow_state(user_id: str, workflow_id: str, updates: dict) -> dict:
    """Update state for a workflow."""
    if USE_SQLITE_STORAGE:
        return update_workflow_state_db(user_id, workflow_id, updates)
    state_path = get_user_workflow_state_path(user_id)
    state = read_json(state_path, {})
    if workflow_id not in state:
        get_workflow_state(user_id, workflow_id)
        state = read_json(state_path, {})
    state[workflow_id].update(updates)
    write_json(state_path, state)
    return state[workflow_id]


def get_all_workflow_states(user_id: str) -> dict:
    """Get all workflow states for a user."""
    if USE_SQLITE_STORAGE:
        return get_all_workflow_states_db(user_id)
    state_path = get_user_workflow_state_path(user_id)
    return read_json(state_path, {})


def get_user_ids_with_state() -> list[str]:
    """All user_ids with at least one workflow state (for scheduler). JSON: scan state files; DB: query."""
    if USE_SQLITE_STORAGE:
        return get_user_ids_with_state_db()
    import os
    from config.settings import DATA_DIR

    out = []
    if not os.path.exists(DATA_DIR):
        return out
    for fn in os.listdir(DATA_DIR):
        if fn.startswith("workflow_state_") and fn.endswith(".json"):
            uid = fn[len("workflow_state_"): -len(".json")]
            out.append(uid)
    return out


def get_user_id_for_workflow(workflow_id: str) -> str | None:
    """Resolve user_id for a workflow_id (for scheduler get_state/update_state)."""
    if USE_SQLITE_STORAGE:
        return get_user_id_for_workflow_db(workflow_id)
    import os
    from config.settings import DATA_DIR

    if not os.path.exists(DATA_DIR):
        return None
    for fn in os.listdir(DATA_DIR):
        if not (fn.startswith("workflow_state_") and fn.endswith(".json")):
            continue
        user_id = fn[len("workflow_state_"): -len(".json")]
        path = os.path.join(DATA_DIR, fn)
        data = read_json(path, {})
        if workflow_id in data:
            return user_id
    return None
