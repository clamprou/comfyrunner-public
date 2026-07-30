"""
Stored Workflows API routes.
"""

import os
import json
import uuid

from fastapi import APIRouter, Request, UploadFile, File, Form, Body

from config.settings import USE_SQLITE_STORAGE
from utils.path_utils import get_user_id_from_request, get_stored_workflow_file_path_by_filename
from utils.filename_utils import generate_unique_filename
from services.stored_workflows_service import (
    get_stored_workflows_metadata,
    get_stored_workflow_file_path,
    create_stored_workflow,
    get_stored_workflow_metadata,
    update_stored_workflow_metadata,
    delete_stored_workflow as delete_stored_workflow_svc,
    mark_stored_workflow_used,
)


router = APIRouter()


@router.get('/stored-workflows')
def get_stored_workflows(request: Request):
    """List all stored workflows with metadata for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        metadata = get_stored_workflows_metadata(user_id)
        workflows = [w for w in metadata.get("workflows", []) if w.get("userId") == user_id]
        return {"success": True, "workflows": workflows}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/stored-workflows')
async def save_stored_workflow(
    request: Request,
    workflow_file: UploadFile = File(...),
    name: str = Form(default=""),
    description: str = Form(default="")
):
    """Save a new workflow for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        workflow_content = await workflow_file.read()
        workflow_json = json.loads(workflow_content.decode('utf-8'))
        workflow_id = uuid.uuid4().hex
        workflow_name = name.strip() if name.strip() else workflow_file.filename or f"Workflow {workflow_id[:8]}"
        if USE_SQLITE_STORAGE:
            filename = generate_unique_filename(user_id, workflow_name)
            workflow_path = get_stored_workflow_file_path_by_filename(user_id, filename)
        else:
            filename = f"{workflow_id}.json"
            workflow_path = get_stored_workflow_file_path(user_id, workflow_id)
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow_json, f, indent=2)
        workflow_metadata = create_stored_workflow(
            user_id=user_id,
            workflow_id=workflow_id,
            name=workflow_name,
            description=description.strip(),
            filename=filename,
            original_filename=workflow_file.filename or "workflow.json",
            file_size=len(workflow_content),
        )
        return {"success": True, "workflow": workflow_metadata}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get('/stored-workflows/{workflow_id}')
def get_stored_workflow(workflow_id: str, request: Request):
    """Retrieve a specific workflow JSON file for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        workflow_meta = get_stored_workflow_metadata(user_id, workflow_id)
        if not workflow_meta:
            return {"success": False, "error": "Workflow not found"}
        workflow_path = get_stored_workflow_file_path(user_id, workflow_id)
        if not os.path.exists(workflow_path):
            return {"success": False, "error": "Workflow file not found"}
        with open(workflow_path, 'r', encoding='utf-8') as f:
            workflow_json = json.load(f)
        return {"success": True, "workflow": workflow_json, "metadata": workflow_meta}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.put('/stored-workflows/{workflow_id}')
def update_stored_workflow(
    workflow_id: str,
    request: Request,
    updates: dict = Body(...)
):
    """Update workflow metadata (name, description, optionally filename) for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        name = str(updates["name"]).strip() if updates.get("name") is not None else None
        description = str(updates["description"]).strip() if updates.get("description") is not None else None
        new_filename = str(updates["filename"]).strip() or None
        if new_filename is not None and not new_filename.endswith(".json"):
            new_filename = f"{new_filename}.json"
        meta = get_stored_workflow_metadata(user_id, workflow_id)
        if not meta:
            return {"success": False, "error": "Workflow not found"}
        old_filename = meta.get("filename")
        old_path = get_stored_workflow_file_path_by_filename(user_id, old_filename) if old_filename else get_stored_workflow_file_path(user_id, workflow_id)
        updated = update_stored_workflow_metadata(
            user_id, workflow_id, name=name, description=description, filename=new_filename
        )
        if not updated:
            return {"success": False, "error": "Workflow not found"}
        if USE_SQLITE_STORAGE and new_filename is not None and old_filename != new_filename:
            new_path = get_stored_workflow_file_path_by_filename(user_id, new_filename)
            if os.path.exists(old_path):
                if os.path.exists(new_path):
                    update_stored_workflow_metadata(
                        user_id, workflow_id,
                        name=updated.get("name"), description=updated.get("description"),
                        filename=old_filename,
                    )
                    return {"success": False, "error": f"Filename already in use: {new_filename}"}
                try:
                    os.rename(old_path, new_path)
                except OSError as e:
                    update_stored_workflow_metadata(
                        user_id, workflow_id,
                        name=updated.get("name"), description=updated.get("description"),
                        filename=old_filename,
                    )
                    return {"success": False, "error": f"Could not rename file: {e}"}
        return {"success": True, "workflow": updated}
    except ValueError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.delete('/stored-workflows/{workflow_id}')
def delete_stored_workflow(workflow_id: str, request: Request):
    """Delete a stored workflow for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        deleted = delete_stored_workflow_svc(user_id, workflow_id)
        if not deleted:
            return {"success": False, "error": "Workflow not found"}
        workflow_path = get_stored_workflow_file_path(user_id, workflow_id)
        if os.path.exists(workflow_path):
            os.remove(workflow_path)
        return {"success": True, "message": "Workflow deleted"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/stored-workflows/{workflow_id}/use')
def mark_workflow_used(workflow_id: str, request: Request):
    """Mark workflow as used (update lastUsed timestamp) for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        updated = mark_stored_workflow_used(user_id, workflow_id)
        if not updated:
            return {"success": False, "error": "Workflow not found"}
        return {"success": True, "workflow": updated}
    except Exception as e:
        return {"success": False, "error": str(e)}
