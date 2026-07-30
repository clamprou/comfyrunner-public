"""
Workflows API routes - Execution and State management.
"""

import os
import logging
import threading
import traceback
from datetime import datetime, timedelta

import requests
from enum import IntEnum

from fastapi import APIRouter, Request, Body, Query

from config.settings import (
    AI_API_BASE_URL,
    USE_SQLITE_STORAGE,
    internal_service_auth_headers,
    is_local_api_server,
)
from services.preferences_service import get_preferences, get_youtube_auto_upload_privacy, uses_platform_llm
from services.prompt_history_service import (
    get_prompt_history,
    clear_prompt_history,
    get_prompt_history_total_count,
)
from utils.path_utils import get_user_id_from_request
from services.workflow_state_service import (
    get_workflow_state,
    update_workflow_state,
    get_all_workflow_states,
)
from services.workflow_cache_service import (
    set_workflows_cache,
    get_workflows_cache,
)
from comfyui_client import ComfyUIClient
from workflow_executor import execute_workflow
from executors.utils import update_state_on_error as executor_update_state_on_error
from executors.video_utils import safe_unlink_ephemeral_upload


router = APIRouter()
logger = logging.getLogger(__name__)


def _youtube_upload_detail(body: dict) -> str:
    d = body.get('detail')
    if d is None:
        return ''
    if isinstance(d, list):
        return str(d)
    return str(d)


def _youtube_upload_error_message(upload_response: requests.Response) -> str:
    content_type = (upload_response.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        try:
            body = upload_response.json()
        except ValueError:
            body = {}
        detail = _youtube_upload_detail(body)
        if detail:
            return detail
    text_snippet = (upload_response.text or "").strip()
    if text_snippet:
        return f"Upload failed ({upload_response.status_code}): {text_snippet[:240]}"
    return f"Upload failed ({upload_response.status_code})"


def _handle_post_success_actions(user_id: str, workflow: dict, workflow_id: str, result: dict):
    """Run non-fatal post-success actions (billing increment + optional YouTube upload)."""
    api_base_url = AI_API_BASE_URL
    is_local_api = is_local_api_server(api_base_url)

    if is_local_api and uses_platform_llm():
        try:
            increment_response = requests.post(
                f"{api_base_url}/api/subscription/increment-execution-internal",
                json={"user_id": user_id},
                headers={"Content-Type": "application/json"},
                timeout=5
            )
            if increment_response.status_code != 200:
                logger.warning(f"Failed to increment execution count: {increment_response.status_code}")
        except Exception as e:
            logger.warning(f"Error incrementing execution count: {e}")

    if not workflow.get("autoUploadToYouTube"):
        logger.info(f"Skipping YouTube upload for workflow {workflow_id}: autoUploadToYouTube is disabled")
        return

    delete_final_output_after_upload = bool((result or {}).get("delete_final_output_after_upload"))
    final_output_path = ((result or {}).get("final_output_path") or "").strip()

    try:
        if not final_output_path:
            update_workflow_state(user_id, workflow_id, {
                "youtubeUploadStatus": "failed",
                "youtubeUploadError": "No final output file path returned",
            })
            return

        if not is_local_api and not internal_service_auth_headers():
            msg = (
                'YouTube upload skipped: AI_API_INTERNAL_TOKEN is not set but AI_API_BASE_URL is remote. '
                'Set INTERNAL_SERVICE_TOKEN on api-server and the same value as AI_API_INTERNAL_TOKEN for '
                'the workflow server (Electron .env.local, packaged internal-service-token.txt from build env).'
            )
            logger.error(msg)
            update_workflow_state(user_id, workflow_id, {
                "youtubeUploadStatus": "failed",
                "youtubeUploadError": msg,
            })
            return

        update_workflow_state(user_id, workflow_id, {
            "youtubeUploadStatus": "uploading",
            "youtubeUploadError": None,
        })
        youtube_privacy = get_youtube_auto_upload_privacy()
        logger.info(
            "Starting YouTube auto-upload for workflow %s (%s), privacy=%s",
            workflow_id,
            api_base_url,
            youtube_privacy,
        )
        try:
            headers = internal_service_auth_headers()
            file_size_mb = os.path.getsize(final_output_path) / (1024 * 1024)
            logger.info(
                "YouTube upload POST %s (%s MB, internal_auth=%s)",
                final_output_path,
                round(file_size_mb, 2),
                'yes' if headers else 'no (localhost API only)',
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
                "YouTube upload HTTP %s for workflow %s",
                upload_response.status_code,
                workflow_id,
            )
            if upload_response.status_code != 200:
                detail = _youtube_upload_error_message(upload_response)
                logger.warning("YouTube upload rejected for workflow %s: %s", workflow_id, detail)
                update_workflow_state(user_id, workflow_id, {
                    "youtubeUploadStatus": "failed",
                    "youtubeUploadError": detail,
                })
                return
            payload = upload_response.json()
            logger.info("YouTube upload finished for workflow %s: %s", workflow_id, payload.get('video_url'))
            update_workflow_state(user_id, workflow_id, {
                "youtubeUploadStatus": "uploaded",
                "youtubeUploadError": None,
                "youtubeVideoUrl": payload.get("video_url"),
                "youtubeUploadedAt": datetime.utcnow().isoformat() + "Z",
            })
        except requests.Timeout as e:
            detail = (
                "Upload timed out after 300s while waiting for API response. "
                "Check api-server logs and network reachability."
            )
            logger.warning("YouTube auto-upload timeout for workflow %s: %s", workflow_id, e)
            update_workflow_state(user_id, workflow_id, {
                "youtubeUploadStatus": "failed",
                "youtubeUploadError": detail,
            })
        except Exception as e:
            logger.warning(f"YouTube auto-upload failed for workflow {workflow_id}: {e}")
            update_workflow_state(user_id, workflow_id, {
                "youtubeUploadStatus": "failed",
                "youtubeUploadError": str(e),
            })
    finally:
        safe_unlink_ephemeral_upload(
            final_output_path if final_output_path else None,
            delete_final_output_after_upload,
        )


@router.post('/workflows/sync')
def sync_workflows(request: Request, workflows: list = Body(...)):
    """
    Sync workflow list from frontend for the current user to in-memory cache
    and, when USE_SQLITE_STORAGE, to DB (workflow_sync).
    Deactivates workflow state for workflows removed from the list so the
    scheduler stops trying to run them.
    """
    user_id = get_user_id_from_request(request)
    if not user_id:
        return {"ok": False, "error": "User ID required"}
    user_workflows = [w for w in workflows if w.get("userId") == user_id]
    old_ids = {w.get("id") for w in get_workflows_cache(user_id) if w.get("id")}
    new_ids = {w.get("id") for w in user_workflows if w.get("id")}
    for removed_id in old_ids - new_ids:
        try:
            update_workflow_state(user_id, removed_id, {"isActive": False, "nextExecutionTime": None})
        except Exception as e:
            logger.warning(f"Could not deactivate state for removed workflow {removed_id}: {e}")
    set_workflows_cache(user_id, user_workflows)
    if USE_SQLITE_STORAGE:
        from db.repositories.workflow_sync_repo import set_workflow_sync_db
        set_workflow_sync_db(user_id, user_workflows)
    return {"ok": True, "count": len(user_workflows)}


@router.post('/workflows/{workflow_id}/activate')
def activate_workflow(workflow_id: str, request: Request):
    """Activate a workflow and start immediate execution for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        # Check subscription before activating
        api_base_url = AI_API_BASE_URL
        is_local_api = is_local_api_server(api_base_url)
        
        if is_local_api and uses_platform_llm():
            try:
                check_response = requests.post(
                    f"{api_base_url}/api/subscription/check-execution-internal",
                    json={"user_id": user_id},
                    headers={"Content-Type": "application/json"},
                    timeout=5
                )
                
                if check_response.status_code == 200:
                    check_data = check_response.json()
                    if not check_data.get("can_execute", False):
                        return {
                            "success": False,
                            "error": check_data.get("message", "Subscription limit reached"),
                            "subscription_error": True
                        }
                elif check_response.status_code == 403:
                    error_data = check_response.json() if check_response.headers.get("content-type", "").startswith("application/json") else {}
                    return {
                        "success": False,
                        "error": error_data.get("detail", "Subscription limit reached"),
                        "subscription_error": True
                    }
            except Exception as e:
                logger.warning(f"Subscription check failed: {e}")
        
        state = get_workflow_state(user_id, workflow_id)
        
        if state.get('isRunning', False):
            return {"success": False, "error": "Cannot activate workflow that is currently running"}
        
        workflows = get_workflows_cache(user_id)
        workflow = next((w for w in workflows if w.get('id') == workflow_id and w.get('userId') == user_id), None)
        
        if not workflow:
            return {"success": False, "error": "Workflow not found"}
        
        update_workflow_state(user_id, workflow_id, {
            "isActive": True,
            "isRunning": True,
            "nextExecutionTime": None
        })
        
        # Get ComfyUI settings
        prefs = get_preferences()
        comfyui_url = prefs.get('comfyUiServer', 'http://127.0.0.1:8188')
        comfyui_path = prefs.get('comfyuiPath')
        output_folder = prefs.get('aiWorkflowsOutputFolder')
        
        def update_state_cb(wf_id: str, updates: dict):
            update_workflow_state(user_id, wf_id, updates)
        
        def get_state_cb(wf_id: str):
            return get_workflow_state(user_id, wf_id)
        
        def execute():
            try:
                result = execute_workflow(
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
                    _handle_post_success_actions(user_id, workflow, workflow_id, result)
            except Exception as e:
                logger.error(f"Workflow activation execution error: {e}")
                traceback.print_exc()
                executor_update_state_on_error(update_state_cb, workflow_id, e)
        
        thread = threading.Thread(target=execute, daemon=True)
        thread.start()
        
        return {
            "success": True,
            "workflow_id": workflow_id,
            "message": "Workflow activated and execution started"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/workflows/deactivate-all')
def deactivate_all_workflows(request: Request):
    """Deactivate all active workflows for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        states = get_all_workflow_states(user_id)
        deactivated_count = 0
        
        for workflow_id, state in states.items():
            if state.get('isActive', False):
                update_workflow_state(user_id, workflow_id, {"isActive": False})
                deactivated_count += 1
        
        return {
            "success": True,
            "message": f"Deactivated {deactivated_count} workflow(s)",
            "count": deactivated_count
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/workflows/{workflow_id}/deactivate')
def deactivate_workflow(workflow_id: str, request: Request):
    """Deactivate a workflow (will stop scheduling after current execution finishes)."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        workflows = get_workflows_cache(user_id)
        workflow = next((w for w in workflows if w.get('id') == workflow_id and w.get('userId') == user_id), None)
        if not workflow:
            return {"success": False, "error": "Workflow not found"}
        
        update_workflow_state(user_id, workflow_id, {"isActive": False})
        
        return {
            "success": True,
            "workflow_id": workflow_id,
            "message": "Workflow deactivated (current execution will finish)"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/workflows/{workflow_id}/cancel')
def cancel_workflow(workflow_id: str, request: Request):
    """Cancel a currently running workflow execution."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        state = get_workflow_state(user_id, workflow_id)
        
        if not state.get('isRunning', False):
            return {"success": False, "error": "Workflow is not currently running"}
        
        workflows = get_workflows_cache(user_id)
        workflow = next((w for w in workflows if w.get('id') == workflow_id and w.get('userId') == user_id), None)
        if not workflow:
            return {"success": False, "error": "Workflow not found"}
        
        schedule_minutes = workflow.get('schedule', 60)
        next_execution = (datetime.utcnow() + timedelta(minutes=schedule_minutes)).isoformat() + 'Z'
        
        update_workflow_state(user_id, workflow_id, {
            "isRunning": False,
            "cancelled": True,
            "nextExecutionTime": next_execution
        })
        
        # Interrupt ComfyUI execution
        try:
            prefs = get_preferences()
            comfyui_url = prefs.get('comfyUiServer', 'http://127.0.0.1:8188')
            client = ComfyUIClient(comfyui_url)
            client.interrupt()
        except Exception as e:
            logger.warning(f"Failed to interrupt ComfyUI: {str(e)}")
        
        return {
            "success": True,
            "workflow_id": workflow_id,
            "message": "Workflow execution cancelled"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get('/workflows/{workflow_id}/status')
def get_workflow_status(workflow_id: str, request: Request):
    """Get status for a specific workflow for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        state = get_workflow_state(user_id, workflow_id)
        return {"success": True, "workflow_id": workflow_id, "state": state}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get('/workflows/status')
def get_all_workflows_status(request: Request):
    """Get status for all workflows for the current user."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        states = get_all_workflow_states(user_id)
        return {"success": True, "states": states}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post('/workflows/{workflow_id}/execute')
def execute_workflow_manual(workflow_id: str, request: Request):
    """Manually execute a workflow (for testing, bypasses schedule)."""
    try:
        user_id = get_user_id_from_request(request)
        if not user_id:
            return {"success": False, "error": "User ID required"}
        
        workflows = get_workflows_cache(user_id)
        workflow = next((w for w in workflows if w.get('id') == workflow_id and w.get('userId') == user_id), None)
        
        if not workflow:
            return {"success": False, "error": "Workflow not found"}
        
        state = get_workflow_state(user_id, workflow_id)
        if state.get('isRunning', False):
            return {"success": False, "error": "Workflow is already running"}
        
        prefs = get_preferences()
        comfyui_url = prefs.get('comfyUiServer', 'http://127.0.0.1:8188')
        comfyui_path = prefs.get('comfyuiPath')
        output_folder = prefs.get('aiWorkflowsOutputFolder')
        
        def update_state_cb(wf_id: str, updates: dict):
            update_workflow_state(user_id, wf_id, updates)
        
        def get_state_cb(wf_id: str):
            return get_workflow_state(user_id, wf_id)
        
        def execute():
            try:
                result = execute_workflow(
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
                    _handle_post_success_actions(user_id, workflow, workflow_id, result)
            except Exception as e:
                logger.error(f"Manual execution error: {e}")
                executor_update_state_on_error(update_state_cb, workflow_id, e)
        
        thread = threading.Thread(target=execute, daemon=True)
        thread.start()
        
        return {
            "success": True,
            "workflow_id": workflow_id,
            "message": "Workflow execution started"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


class PromptHistoryDisplayLimit(IntEnum):
    """Allowed page sizes for execution history modal (stored records cap is 50)."""

    TEN = 10
    TWENTY = 20
    FIFTY = 50


@router.get('/workflows/{workflow_id}/prompt-history')
def get_workflow_prompt_history(
    workflow_id: str,
    request: Request,
    limit: PromptHistoryDisplayLimit = Query(
        PromptHistoryDisplayLimit.FIFTY,
        description="How many newest runs to return (display filter only)",
    ),
    offset: int = Query(0, ge=0),
):
    """Get paginated prompt / execution history for a specific workflow."""
    try:
        user_id = get_user_id_from_request(request) or ""
        total = get_prompt_history_total_count(workflow_id, user_id)
        history = get_prompt_history(workflow_id, user_id, limit=limit, offset=offset)
        n = len(history)
        return {
            "success": True,
            "workflow_id": workflow_id,
            "history": history,
            "count": n,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + n < total,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.delete('/workflows/{workflow_id}/prompt-history')
def clear_workflow_prompt_history(workflow_id: str, request: Request):
    """Clear prompt history for a specific workflow."""
    try:
        user_id = get_user_id_from_request(request) or ""
        clear_prompt_history(workflow_id, user_id)
        return {
            "success": True,
            "workflow_id": workflow_id,
            "message": "Prompt history cleared"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
