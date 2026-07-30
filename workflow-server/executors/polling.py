"""
ComfyUI polling utilities.

Provides functionality to poll ComfyUI for workflow completion status.
"""

import logging
import time
from typing import Optional

import requests

from config.settings import effective_workflow_completion_timeout
from executors.utils import check_cancellation, get_workflow_server_url

logger = logging.getLogger(__name__)


def poll_for_completion(
    prompt_id: str, 
    comfyui_url: str, 
    timeout: Optional[int] = None, 
    workflow_id: Optional[str] = None,
    get_state_callback=None,
    update_state_callback=None
) -> None:
    """
    Poll ComfyUI for workflow completion.
    
    This function blocks until ComfyUI reports the workflow as 'completed',
    or until timeout is reached. It will NOT return early - it only returns
    when ComfyUI has actually finished execution.
    
    Args:
        prompt_id: ComfyUI prompt ID to poll for.
        comfyui_url: ComfyUI server URL.
        timeout: Maximum time to wait in seconds (default: 24 hours).
        workflow_id: Optional workflow ID for cancellation checking.
        get_state_callback: Optional callback to get workflow state.
        update_state_callback: Optional callback to update workflow state.
        
    Raises:
        Exception: If workflow is cancelled or ComfyUI reports an error.
        TimeoutError: If workflow doesn't complete within timeout.
    """
    timeout = effective_workflow_completion_timeout(timeout)
    start_time = time.time()
    poll_interval = 2  # Poll every 2 seconds
    last_status = None
    server_url = get_workflow_server_url()
    
    logger.debug(f"Starting to poll for ComfyUI completion: prompt_id={prompt_id}, timeout={timeout}s")
    
    while time.time() - start_time < timeout:
        # Check for cancellation
        if workflow_id and get_state_callback:
            if check_cancellation(workflow_id, get_state_callback):
                logger.info(f"Workflow {workflow_id} was cancelled during polling")
                raise Exception("Workflow execution was cancelled")
        
        try:
            response = requests.get(
                f'{server_url}/status/{prompt_id}',
                params={'comfyui_url': comfyui_url},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    status = result.get('status')
                    progress = result.get('progress', 0)
                    
                    # Update progress in workflow state
                    if update_state_callback and workflow_id:
                        if status == 'pending':
                            mapped_progress = 40
                        elif status == 'running':
                            mapped_progress = 40
                        elif status == 'completed':
                            mapped_progress = 95
                        else:
                            mapped_progress = 40
                        
                        update_state_callback(workflow_id, {
                            "executionPhase": "executing_comfyui",
                            "executionProgress": mapped_progress
                        })
                    
                    # Log status changes
                    if status != last_status:
                        logger.debug(f"ComfyUI status for prompt {prompt_id}: {status} (was: {last_status})")
                        last_status = status
                    
                    if status == 'completed':
                        logger.info(f"ComfyUI execution completed for prompt {prompt_id}")
                        if update_state_callback and workflow_id:
                            update_state_callback(workflow_id, {
                                "executionProgress": 100
                            })
                        return  # Success
                    elif status == 'error':
                        error_msg = result.get('message', 'Unknown error')
                        logger.error(f"ComfyUI execution error for prompt {prompt_id}: {error_msg}")
                        raise Exception(f"ComfyUI execution error: {error_msg}")
                else:
                    error_msg = result.get('message', 'Unknown error')
                    logger.warning(f"Status check returned success=False for prompt {prompt_id}: {error_msg}")
        
        except requests.exceptions.RequestException as e:
            logger.warning(f"Network error while polling for prompt {prompt_id}: {e}")
        
        time.sleep(poll_interval)
    
    # Timeout reached
    elapsed = time.time() - start_time
    logger.warning(f"Polling timeout reached for prompt {prompt_id} after {elapsed:.1f}s")
    raise TimeoutError(f"Workflow execution timed out after {timeout} seconds")
