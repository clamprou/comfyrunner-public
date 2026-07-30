"""
Executor utility functions.

Provides common utilities used across all executor modules:
- Cancellation checking
- Connection error detection
- State update helpers
- Request data building
"""

import os
from typing import Dict, Optional
from datetime import datetime, timedelta

import requests

from utils.user_errors import sanitize_execution_error


def check_cancellation(workflow_id: str, get_state_callback) -> bool:
    """
    Check if workflow execution has been cancelled.
    
    Args:
        workflow_id: Workflow ID to check.
        get_state_callback: Callback to get workflow state.
        
    Returns:
        True if cancelled, False otherwise.
    """
    if not get_state_callback:
        return False
    
    try:
        state = get_state_callback(workflow_id)
        return state.get('cancelled', False)
    except Exception:
        return False


def is_comfyui_connection_error(exception: Exception) -> bool:
    """
    Check if an exception indicates ComfyUI server is offline/not reachable.
    
    Args:
        exception: The exception to check.
        
    Returns:
        True if the exception indicates a connection error, False otherwise.
    """
    error_str = str(exception).lower()
    error_type = type(exception).__name__
    
    # Check for connection-related error patterns
    connection_patterns = [
        "connection refused",
        "failed to establish a new connection",
        "max retries exceeded",
        "target machine actively refused",
        "actively refused",
        "httpconnectionpool",
        "newconnectionerror",
        "connectionerror",
        "connection aborted",
        "name or service not known",
        "nodename nor servname provided"
    ]
    
    # Check if error message contains any connection pattern
    for pattern in connection_patterns:
        if pattern in error_str:
            return True
    
    # Check exception type
    if "ConnectionError" in error_type or "ConnectionRefusedError" in error_type:
        return True
    
    # Check for requests library connection errors
    if isinstance(exception, (requests.exceptions.ConnectionError, requests.exceptions.ConnectTimeout)):
        return True
    
    return False


def get_workflow_server_url() -> str:
    """
    Get the workflow server URL for internal API calls.
    
    Returns:
        The workflow server base URL.
    """
    return os.getenv('WORKFLOW_SERVER_URL', 'http://127.0.0.1:8000')


def build_generation_data(
    prompt: str,
    comfyui_url: str,
    advanced_settings: Optional[Dict] = None,
    is_video: bool = True
) -> Dict:
    """
    Build the data dict for generation API calls with advanced settings.
    
    Args:
        prompt: The prompt text.
        comfyui_url: ComfyUI server URL.
        advanced_settings: Optional dict of advanced settings.
        is_video: If True, include video-specific settings (fps, length).
        
    Returns:
        Dict ready to be used as form data.
    """
    advanced_settings = advanced_settings or {}
    
    data = {
        'prompt': prompt,
        'comfyui_url': comfyui_url
    }
    
    # Add common advanced settings
    if advanced_settings.get('negativePrompt'):
        data['negative_prompt'] = advanced_settings['negativePrompt']
    if advanced_settings.get('width'):
        data['width'] = advanced_settings['width']
    if advanced_settings.get('height'):
        data['height'] = advanced_settings['height']
    if advanced_settings.get('steps'):
        data['steps'] = advanced_settings['steps']
    if advanced_settings.get('seed'):
        data['seed'] = advanced_settings['seed']
    
    # Add video-specific settings
    if is_video:
        if advanced_settings.get('fps'):
            data['fps'] = advanced_settings['fps']
        if advanced_settings.get('length'):
            data['length'] = advanced_settings['length']
    
    return data


def _execution_failure_timestamp() -> str:
    return datetime.utcnow().isoformat() + "Z"


def apply_execution_failure_from_result(update_state_callback, workflow_id: str, result: dict) -> None:
    """
    Persist failure outcome from an executor return dict (success: False).
    Deactivates the workflow except for user cancellation.
    """
    if not update_state_callback:
        return
    if result.get("cancelled"):
        update_state_callback(
            workflow_id,
            {
                "isRunning": False,
                "cancelled": False,
                "executionPhase": None,
                "executionProgress": 0,
            },
        )
        return
    err = sanitize_execution_error(result.get("error") or "Unknown error")
    update_state_callback(
        workflow_id,
        {
            "isRunning": False,
            "isActive": False,
            "lastExecutionError": err,
            "lastExecutionErrorAt": _execution_failure_timestamp(),
            "lastExecutionIsComfyUIOffline": bool(result.get("isComfyUIOffline")),
            "executionPhase": None,
            "executionProgress": 0,
            "nextExecutionTime": None,
        },
    )


def update_state_on_error(update_state_callback, workflow_id: str, exception: Exception) -> None:
    """
    Update workflow state when an error occurs.
    On real failures: deactivate, store error details for the UI.
    On user cancellation: stop running only; leave activation as-is.
    """
    if not update_state_callback:
        return

    msg = sanitize_execution_error(exception)
    if "cancelled" in msg.lower():
        update_state_callback(
            workflow_id,
            {
                "isRunning": False,
                "cancelled": False,
                "executionPhase": None,
                "executionProgress": 0,
            },
        )
        return

    update_state_callback(
        workflow_id,
        {
            "isRunning": False,
            "isActive": False,
            "lastExecutionError": msg,
            "lastExecutionErrorAt": _execution_failure_timestamp(),
            "lastExecutionIsComfyUIOffline": is_comfyui_connection_error(exception),
            "executionPhase": None,
            "executionProgress": 0,
            "nextExecutionTime": None,
        },
    )


def update_state_on_completion(
    update_state_callback,
    get_state_callback,
    workflow_id: str,
    schedule_minutes: int
) -> None:
    """
    Update workflow state after successful completion.
    
    Args:
        update_state_callback: Callback to update state.
        get_state_callback: Callback to get current state.
        workflow_id: The workflow ID.
        schedule_minutes: Minutes until next execution.
    """
    if not update_state_callback:
        return
    
    next_execution = datetime.utcnow() + timedelta(minutes=schedule_minutes)
    
    current_count = 0
    if get_state_callback:
        current_state = get_state_callback(workflow_id)
        current_count = current_state.get('executionCount', 0)
    
    update_state_callback(workflow_id, {
        "isRunning": False,
        "executionCount": current_count + 1,
        "nextExecutionTime": next_execution.isoformat() + 'Z',
        "cancelled": False,
        "lastExecutionError": None,
        "lastExecutionErrorAt": None,
        "lastExecutionIsComfyUIOffline": False,
    })
