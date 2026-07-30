"""
Scheduler configuration and initialization.

This module contains the scheduler callbacks and initialization logic
extracted from main.py for better organization.
"""

import os
import json
import logging
import traceback
from datetime import datetime
from typing import Dict, Callable, Optional
import requests

from config.settings import (
    AI_API_BASE_URL,
    DATA_DIR,
    USE_SQLITE_STORAGE,
    internal_service_auth_headers,
    is_local_api_server,
)
from utils.json_utils import read_json
from services.preferences_service import get_preferences, get_youtube_auto_upload_privacy, uses_platform_llm
from services.stored_workflows_service import (
    get_stored_workflows_metadata,
    get_stored_workflow_file_path,
)
from services.workflow_state_service import (
    get_workflow_state,
    update_workflow_state,
    get_all_workflow_states,
    get_user_ids_with_state,
    get_user_id_for_workflow,
)
from services.workflow_cache_service import (
    get_workflows_cache_all,
    set_workflows_cache,
)
from executors.video_utils import safe_unlink_ephemeral_upload


logger = logging.getLogger(__name__)


def _youtube_upload_error_message(upload_response: requests.Response) -> str:
    content_type = (upload_response.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        try:
            body = upload_response.json()
        except ValueError:
            body = {}
        detail = body.get("detail")
        if detail is not None:
            return str(detail)
    text_snippet = (upload_response.text or "").strip()
    if text_snippet:
        return f"Upload failed ({upload_response.status_code}): {text_snippet[:240]}"
    return f"Upload failed ({upload_response.status_code})"


def create_get_workflows_callback() -> Callable:
    """
    Create the get_workflows callback for the scheduler.
    
    Returns all active workflows from state files and cache, with user_id attached.
    """
    def get_workflows():
        all_workflows = []
        active_workflow_ids_by_user = {}

        if USE_SQLITE_STORAGE:
            for user_id in get_user_ids_with_state():
                try:
                    states = get_all_workflow_states(user_id)
                    for workflow_id, state in states.items():
                        if (state.get('isActive', False) and
                            not state.get('isRunning', False) and
                            not state.get('cancelled', False)):
                            next_execution = state.get('nextExecutionTime')
                            if next_execution is not None:
                                if user_id not in active_workflow_ids_by_user:
                                    active_workflow_ids_by_user[user_id] = []
                                active_workflow_ids_by_user[user_id].append((workflow_id, state))
                except Exception as e:
                    logger.warning(f"Error loading states for user {user_id}: {e}")
        else:
            state_files = []
            if os.path.exists(DATA_DIR):
                for fn in os.listdir(DATA_DIR):
                    if fn.startswith('workflow_state_') and fn.endswith('.json'):
                        state_files.append(os.path.join(DATA_DIR, fn))
            for state_file in state_files:
                try:
                    filename = os.path.basename(state_file)
                    if filename.startswith('workflow_state_') and filename.endswith('.json'):
                        user_id = filename[len('workflow_state_'):-len('.json')]
                        states = read_json(state_file, {})
                        for workflow_id, state in states.items():
                            if (state.get('isActive', False) and
                                not state.get('isRunning', False) and
                                not state.get('cancelled', False)):
                                next_execution = state.get('nextExecutionTime')
                                if next_execution is not None:
                                    if user_id not in active_workflow_ids_by_user:
                                        active_workflow_ids_by_user[user_id] = []
                                    active_workflow_ids_by_user[user_id].append((workflow_id, state))
                except Exception as e:
                    logger.warning(f"Error reading state file {state_file}: {e}")
        
        # Get workflow data from cache or stored workflows
        workflows_cache = get_workflows_cache_all()
        for user_id, workflow_items in active_workflow_ids_by_user.items():
            cached_workflows = workflows_cache.get(user_id, [])
            cached_workflow_dict = {w.get('id'): w for w in cached_workflows}
            
            for workflow_item in workflow_items:
                if isinstance(workflow_item, tuple):
                    workflow_id, workflow_state = workflow_item
                else:
                    workflow_id = workflow_item
                    workflow_state = {}
                
                workflow = cached_workflow_dict.get(workflow_id)
                
                # If not in cache, try to load from stored workflows
                if not workflow:
                    try:
                        metadata = get_stored_workflows_metadata(user_id)
                        workflow_meta = next(
                            (w for w in metadata.get("workflows", []) 
                             if w.get("id") == workflow_id and w.get("userId") == user_id), 
                            None
                        )
                        
                        if workflow_meta:
                            workflow_path = get_stored_workflow_file_path(user_id, workflow_id)
                            if os.path.exists(workflow_path):
                                with open(workflow_path, 'r', encoding='utf-8') as f:
                                    workflow_json = json.load(f)
                                
                                workflow = {
                                    'id': workflow_id,
                                    'name': workflow_meta.get('name', 'Unnamed'),
                                    'userId': user_id,
                                    'videoWorkflowFile': workflow_json,
                                    'concept': workflow_meta.get('name', '') or 'Workflow',
                                    'schedule': 60,
                                    'numberOfClips': 1
                                }
                                
                                if not any(w.get('id') == workflow_id for w in cached_workflows):
                                    cached_workflows.append(workflow)
                                    set_workflows_cache(user_id, cached_workflows)
                                    cached_workflow_dict[workflow_id] = workflow
                                
                                logger.info(f"Loaded active workflow {workflow_id} (user {user_id}) from stored workflows")
                            else:
                                logger.warning(f"Active workflow {workflow_id} (user {user_id}) file not found")
                                try:
                                    update_workflow_state(user_id, workflow_id, {"isActive": False, "nextExecutionTime": None})
                                    logger.info(f"Deactivated orphaned workflow state for {workflow_id} (user {user_id}) - file missing")
                                except Exception as cleanup_err:
                                    logger.warning(f"Could not deactivate orphaned state for {workflow_id}: {cleanup_err}")
                        else:
                            all_stored_ids = [w.get("id") for w in metadata.get("workflows", [])]
                            logger.warning(
                                f"Active workflow {workflow_id} (user {user_id}) not found. "
                                f"Stored workflow IDs: {all_stored_ids}"
                            )
                            try:
                                update_workflow_state(user_id, workflow_id, {"isActive": False, "nextExecutionTime": None})
                                logger.info(f"Deactivated orphaned workflow state for {workflow_id} (user {user_id})")
                            except Exception as cleanup_err:
                                logger.warning(f"Could not deactivate orphaned state for {workflow_id}: {cleanup_err}")
                    except Exception as e:
                        logger.warning(f"Error loading workflow {workflow_id} (user {user_id}): {e}")
                        traceback.print_exc()
                        try:
                            update_workflow_state(user_id, workflow_id, {"isActive": False, "nextExecutionTime": None})
                            logger.info(f"Deactivated orphaned workflow state for {workflow_id} (user {user_id}) after load error")
                        except Exception as cleanup_err:
                            logger.warning(f"Could not deactivate orphaned state for {workflow_id}: {cleanup_err}")
                
                if workflow:
                    has_video = workflow.get('videoWorkflowFile')
                    has_image = workflow.get('imageWorkflowFile')
                    if has_video or has_image:
                        workflow_with_user = workflow.copy()
                        workflow_with_user['_scheduler_user_id'] = user_id
                        if not workflow_with_user.get('concept'):
                            workflow_with_user['concept'] = workflow_with_user.get('name', 'Workflow')
                        if not workflow_with_user.get('schedule'):
                            workflow_with_user['schedule'] = 60
                        all_workflows.append(workflow_with_user)
                    else:
                        logger.warning(f"Active workflow {workflow_id} (user {user_id}) missing workflow files")
                else:
                    logger.warning(f"Active workflow {workflow_id} (user {user_id}) could not be loaded")
                    try:
                        update_workflow_state(user_id, workflow_id, {"isActive": False, "nextExecutionTime": None})
                        logger.info(f"Deactivated orphaned workflow state for {workflow_id} (user {user_id})")
                    except Exception as cleanup_err:
                        logger.warning(f"Could not deactivate orphaned state for {workflow_id}: {cleanup_err}")
        
        if all_workflows:
            logger.debug(f"Scheduler found {len(all_workflows)} active workflow(s) to check")
        return all_workflows
    
    return get_workflows


def create_get_state_callback() -> Callable:
    """
    Create the get_state callback for the scheduler.
    Gets workflow state by finding user_id from cache, state files, or DB.
    """
    def get_state(workflow_id: str):
        if USE_SQLITE_STORAGE:
            user_id = get_user_id_for_workflow(workflow_id)
            if user_id:
                return get_workflow_state(user_id, workflow_id)
            return {"isActive": False, "isRunning": False, "nextExecutionTime": None}
        workflows_cache = get_workflows_cache_all()
        for user_id, workflows in workflows_cache.items():
            for workflow in workflows:
                if workflow.get('id') == workflow_id:
                    return get_workflow_state(user_id, workflow_id)
        if os.path.exists(DATA_DIR):
            for filename in os.listdir(DATA_DIR):
                if filename.startswith('workflow_state_') and filename.endswith('.json'):
                    user_id = filename[len('workflow_state_'):-len('.json')]
                    state = get_workflow_state(user_id, workflow_id)
                    if state.get('isActive') is not None or state.get('lastExecutionTime') is not None:
                        return state
        return {"isActive": False, "isRunning": False, "nextExecutionTime": None}

    return get_state


def create_update_state_callback() -> Callable:
    """
    Create the update_state callback for the scheduler.
    Updates workflow state by finding user_id from cache, state files, or DB.
    """
    def update_state(workflow_id: str, updates: dict):
        if USE_SQLITE_STORAGE:
            user_id = get_user_id_for_workflow(workflow_id)
            if user_id:
                update_workflow_state(user_id, workflow_id, updates)
                return
            logger.warning(f"Could not find user for workflow {workflow_id} when updating state")
            return
        workflows_cache = get_workflows_cache_all()
        for user_id, workflows in workflows_cache.items():
            for workflow in workflows:
                if workflow.get('id') == workflow_id:
                    update_workflow_state(user_id, workflow_id, updates)
                    return
        if os.path.exists(DATA_DIR):
            for filename in os.listdir(DATA_DIR):
                if filename.startswith('workflow_state_') and filename.endswith('.json'):
                    user_id = filename[len('workflow_state_'):-len('.json')]
                    state = get_workflow_state(user_id, workflow_id)
                    if state.get('isActive') is not None or state.get('lastExecutionTime') is not None:
                        update_workflow_state(user_id, workflow_id, updates)
                        return
        logger.warning(f"Could not find user for workflow {workflow_id} when updating state")

    return update_state


def create_execute_workflow_callback(execute_workflow_func: Callable) -> Callable:
    """
    Create the execute_workflow callback for the scheduler.
    
    Executes workflow with current ComfyUI settings from preferences.
    
    Args:
        execute_workflow_func: The execute_workflow function from workflow_executor.
    """
    def exec_workflow(workflow: dict, workflow_id: str):
        user_id = workflow.get('_scheduler_user_id') or workflow.get('userId')
        
        if not user_id:
            logger.error(f"Cannot execute workflow {workflow_id}: no user_id found")
            return {"success": False, "error": "User ID not found"}
        
        prefs = get_preferences()
        comfyui_url = prefs.get('comfyUiServer', 'http://127.0.0.1:8188')
        comfyui_path = prefs.get('comfyuiPath')
        output_folder = prefs.get('aiWorkflowsOutputFolder')
        
        def update_state_cb(wf_id: str, updates: dict):
            update_workflow_state(user_id, wf_id, updates)
        
        def get_state_cb(wf_id: str):
            return get_workflow_state(user_id, wf_id)
        result = execute_workflow_func(
            workflow=workflow,
            workflow_id=workflow_id,
            comfyui_url=comfyui_url,
            comfyui_path=comfyui_path,
            output_folder=output_folder,
            update_state_callback=update_state_cb,
            get_state_callback=get_state_cb,
            user_id=user_id
        )

        if result.get("success"):
            api_base_url = AI_API_BASE_URL
            is_local_api = is_local_api_server(api_base_url)
            if is_local_api and uses_platform_llm():
                try:
                    requests.post(
                        f"{api_base_url}/api/subscription/increment-execution-internal",
                        json={"user_id": user_id},
                        headers={"Content-Type": "application/json"},
                        timeout=5,
                    )
                except Exception as e:
                    logger.warning(f"Error incrementing execution count (scheduler): {e}")

            if workflow.get("autoUploadToYouTube"):
                delete_final_output_after_upload = bool(result.get("delete_final_output_after_upload"))
                final_output_path_raw = result.get("final_output_path") or ""
                final_output_path = final_output_path_raw.strip()

                try:
                    if not final_output_path:
                        update_workflow_state(user_id, workflow_id, {
                            "youtubeUploadStatus": "failed",
                            "youtubeUploadError": "No final output file path returned",
                        })
                    elif not is_local_api and not internal_service_auth_headers():
                        msg = (
                            "YouTube upload skipped: AI_API_INTERNAL_TOKEN is not set but AI_API_BASE_URL is remote. "
                            "Set matching INTERNAL_SERVICE_TOKEN (api-server) and AI_API_INTERNAL_TOKEN (workflow server)."
                        )
                        logger.error(msg)
                        update_workflow_state(user_id, workflow_id, {
                            "youtubeUploadStatus": "failed",
                            "youtubeUploadError": msg,
                        })
                    else:
                        update_workflow_state(user_id, workflow_id, {
                            "youtubeUploadStatus": "uploading",
                            "youtubeUploadError": None,
                        })
                        headers = internal_service_auth_headers()
                        youtube_privacy = get_youtube_auto_upload_privacy()
                        logger.info(
                            "Starting YouTube auto-upload (scheduler) for workflow %s (%s), privacy=%s",
                            workflow_id,
                            api_base_url,
                            youtube_privacy,
                        )
                        try:
                            logger.info(
                                "YouTube upload POST (scheduler) %s (%s MB, internal_auth=%s)",
                                final_output_path,
                                round(os.path.getsize(final_output_path) / (1024 * 1024), 2),
                                "yes" if headers else "no",
                            )
                            with open(final_output_path, "rb") as video_file:
                                upload_response = requests.post(
                                    f"{api_base_url}/api/youtube/upload-workflow-internal",
                                    data={
                                        "user_id": user_id,
                                        "title": workflow.get("name") or f"Workflow {workflow_id}",
                                        "description": workflow.get("description") or "",
                                        "privacy_status": youtube_privacy,
                                    },
                                    files={"file": (os.path.basename(final_output_path), video_file, "video/mp4")},
                                    headers=headers,
                                    timeout=300,
                                )
                            logger.info(
                                "YouTube upload HTTP %s (scheduler) workflow %s",
                                upload_response.status_code,
                                workflow_id,
                            )
                            if upload_response.status_code == 200:
                                payload = upload_response.json()
                                logger.info(
                                    "YouTube upload finished (scheduler) %s: %s",
                                    workflow_id,
                                    payload.get("video_url"),
                                )
                                update_workflow_state(user_id, workflow_id, {
                                    "youtubeUploadStatus": "uploaded",
                                    "youtubeUploadError": None,
                                    "youtubeVideoUrl": payload.get("video_url"),
                                    "youtubeUploadedAt": datetime.utcnow().isoformat() + "Z",
                                })
                            else:
                                detail = _youtube_upload_error_message(upload_response)
                                logger.warning("YouTube upload rejected (scheduler) %s: %s", workflow_id, detail)
                                update_workflow_state(user_id, workflow_id, {
                                    "youtubeUploadStatus": "failed",
                                    "youtubeUploadError": detail,
                                })
                        except Exception as e:
                            logger.warning(f"YouTube auto-upload failed (scheduler) for {workflow_id}: {e}")
                            update_workflow_state(user_id, workflow_id, {
                                "youtubeUploadStatus": "failed",
                                "youtubeUploadError": str(e),
                            })
                finally:
                    safe_unlink_ephemeral_upload(
                        final_output_path if final_output_path else None,
                        delete_final_output_after_upload,
                    )
            else:
                logger.info(f"Skipping YouTube upload (scheduler) for workflow {workflow_id}: autoUploadToYouTube is disabled")
        return result
    
    return exec_workflow


def create_get_preferences_callback() -> Callable:
    """Create the get_preferences callback for the scheduler."""
    def get_prefs():
        return get_preferences()
    return get_prefs


def setup_scheduler(execute_workflow_func: Callable):
    """
    Set up and initialize the workflow scheduler with all callbacks.
    
    Args:
        execute_workflow_func: The execute_workflow function from workflow_executor.
        
    Returns:
        Initialized WorkflowScheduler instance.
    """
    from workflow_scheduler import initialize_scheduler
    
    scheduler = initialize_scheduler(
        get_workflows_callback=create_get_workflows_callback(),
        get_workflow_state_callback=create_get_state_callback(),
        update_workflow_state_callback=create_update_state_callback(),
        execute_workflow_callback=create_execute_workflow_callback(execute_workflow_func),
        get_preferences_callback=create_get_preferences_callback()
    )
    
    return scheduler
