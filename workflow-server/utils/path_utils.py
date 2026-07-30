"""
Path utility functions.
"""

import os
from typing import Optional
from fastapi import Request

from config.settings import DATA_DIR, STORED_WORKFLOWS_USERS_DIR


def get_user_id_from_request(request: Request) -> Optional[str]:
    """Extract user ID from request headers."""
    return request.headers.get('X-User-Id')


def get_user_stored_workflows_dir(user_id: str) -> str:
    """Get the directory for a user's stored workflows."""
    user_dir = os.path.join(STORED_WORKFLOWS_USERS_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    return user_dir


def get_user_stored_workflows_metadata_path(user_id: str) -> str:
    """Get the path to user's stored workflows metadata file."""
    return os.path.join(get_user_stored_workflows_dir(user_id), 'metadata.json')


def get_user_workflow_state_path(user_id: str) -> str:
    """Get the path to user's workflow state file."""
    return os.path.join(DATA_DIR, f'workflow_state_{user_id}.json')


def get_stored_workflow_file_path_by_filename(user_id: str, filename: str) -> str:
    """Get the path to a stored workflow JSON file by (user_id, filename)."""
    user_dir = os.path.join(STORED_WORKFLOWS_USERS_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    return os.path.join(user_dir, filename)
