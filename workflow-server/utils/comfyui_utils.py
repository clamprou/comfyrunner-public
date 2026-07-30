"""
ComfyUI utility functions for workflow queueing and result retrieval.
"""

import os
import logging
import time
import traceback
from typing import Optional

import requests

from comfyui_client import ComfyUIClient, extract_comfyui_output_files
from config.settings import effective_workflow_completion_timeout

logger = logging.getLogger(__name__)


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
    
    for pattern in connection_patterns:
        if pattern in error_str:
            return True
    
    if "ConnectionError" in error_type or "ConnectionRefusedError" in error_type:
        return True
    
    if isinstance(exception, (requests.exceptions.ConnectionError, requests.exceptions.ConnectTimeout)):
        return True
    
    return False


def queue_comfyui_workflow(
    workflow_json: dict, 
    prompt_text: str, 
    comfyui_url: str = "http://127.0.0.1:8188", 
    negative_prompt: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    steps: Optional[int] = None,
    cfg_scale: Optional[float] = None,
    fps: Optional[int] = None,
    length: Optional[int] = None,
    seed: Optional[int] = None
) -> dict:
    """
    Queue a ComfyUI workflow and return result dict with prompt_id and error info.
    
    Args:
        workflow_json: The workflow JSON data.
        prompt_text: The positive prompt text.
        comfyui_url: URL of the ComfyUI server.
        negative_prompt: Optional negative prompt.
        width: Optional width override.
        height: Optional height override.
        steps: Optional steps override.
        cfg_scale: Optional CFG scale override.
        fps: Optional FPS override (for video).
        length: Optional length override (for video).
        seed: Optional seed override.
        
    Returns:
        Dict with 'success', 'prompt_id' (if successful), 'error' (if failed),
        and 'isComfyUIOffline' flag.
    """
    try:
        client = ComfyUIClient(comfyui_url)
        
        # Modify workflow to use the prompt text (positive and negative)
        modified_workflow = client.modify_workflow_prompt(workflow_json, prompt_text, negative_prompt)
        
        # Modify workflow dimensions and sampler settings
        modified_workflow = client.modify_workflow_settings(
            modified_workflow, width, height, steps, cfg_scale, fps, length, seed
        )
        
        # Extract workflow data for API format
        if 'workflow' in modified_workflow and isinstance(modified_workflow['workflow'], dict):
            workflow_to_queue = modified_workflow['workflow']
        elif 'prompt' in modified_workflow and isinstance(modified_workflow['prompt'], dict):
            workflow_to_queue = modified_workflow['prompt']
        else:
            workflow_to_queue = modified_workflow
        
        # Queue the prompt and return prompt_id immediately
        queue_result = client.queue_prompt(workflow_to_queue)
        prompt_id = queue_result["prompt_id"]
        
        return {
            "success": True,
            "prompt_id": prompt_id,
            "isComfyUIOffline": False
        }
            
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        return {
            "success": False,
            "error": str(e),
            "isComfyUIOffline": is_offline
        }


def queue_comfyui_image_to_video(
    workflow_json: dict, 
    image_data: bytes, 
    image_filename: str, 
    comfyui_url: str = "http://127.0.0.1:8188", 
    comfyui_path: Optional[str] = None, 
    positive_prompt: Optional[str] = None, 
    negative_prompt: Optional[str] = None, 
    fps: Optional[int] = None, 
    steps: Optional[int] = None, 
    length: Optional[int] = None, 
    seed: Optional[int] = None
) -> dict:
    """
    Queue a ComfyUI image-to-video workflow.
    
    Args:
        workflow_json: The workflow JSON data.
        image_data: Binary image data.
        image_filename: Filename for the image.
        comfyui_url: URL of the ComfyUI server.
        comfyui_path: Path to ComfyUI installation.
        positive_prompt: Optional positive prompt.
        negative_prompt: Optional negative prompt.
        fps: Optional FPS override.
        steps: Optional steps override.
        length: Optional length override.
        seed: Optional seed override.
        
    Returns:
        Dict with 'success', 'prompt_id' (if successful), 'error' (if failed),
        and 'isComfyUIOffline' flag.
    """
    try:
        client = ComfyUIClient(comfyui_url)
        
        if not comfyui_path or not os.path.exists(comfyui_path):
            return {
                "success": False,
                "error": "ComfyUI path not configured. Please set ComfyUI folder path in settings.",
                "isComfyUIOffline": False
            }
        
        # Upload image to ComfyUI input directory
        input_dir = os.path.join(comfyui_path, 'ComfyUI', 'input')
        os.makedirs(input_dir, exist_ok=True)
        
        input_path = os.path.join(input_dir, image_filename)
        with open(input_path, 'wb') as f:
            f.write(image_data)
        
        logger.info(f"Uploaded image to ComfyUI input: {input_path}")
        
        # Modify workflow to use the uploaded image
        modified_workflow = client.modify_workflow_image_input(workflow_json, image_data, image_filename)
        
        # Modify prompts if provided
        if positive_prompt or negative_prompt:
            modified_workflow = client.modify_workflow_prompt(
                modified_workflow, positive_prompt or "", negative_prompt
            )
        
        # Modify workflow settings (fps, steps, length, seed)
        modified_workflow = client.modify_workflow_settings(
            modified_workflow, None, None, steps, None, fps, length, seed
        )
        
        # Extract workflow data for API format
        if 'workflow' in modified_workflow and isinstance(modified_workflow['workflow'], dict):
            workflow_to_queue = modified_workflow['workflow']
        elif 'prompt' in modified_workflow and isinstance(modified_workflow['prompt'], dict):
            workflow_to_queue = modified_workflow['prompt']
        else:
            workflow_to_queue = modified_workflow
        
        # Queue the prompt and return prompt_id immediately
        queue_result = client.queue_prompt(workflow_to_queue)
        prompt_id = queue_result["prompt_id"]
        
        return {
            "success": True,
            "prompt_id": prompt_id,
            "isComfyUIOffline": False
        }
            
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        return {
            "success": False,
            "error": str(e),
            "isComfyUIOffline": is_offline
        }


def get_comfyui_result(
    prompt_id: str, 
    comfyui_url: str = "http://127.0.0.1:8188", 
    comfyui_path: Optional[str] = None
) -> dict:
    """
    Get the result of a completed ComfyUI workflow.
    Polls until completion or timeout.
    
    Args:
        prompt_id: The ComfyUI prompt ID.
        comfyui_url: URL of the ComfyUI server.
        comfyui_path: Path to ComfyUI installation.
        
    Returns:
        Dict with 'filename' and 'subfolder' of the output file.
    
    Raises:
        TimeoutError: If execution times out.
        Exception: If output file not found or ComfyUI path not configured.
    """
    try:
        client = ComfyUIClient(comfyui_url)
        
        timeout = effective_workflow_completion_timeout(None)
        start_time = time.time()
        result = None
        
        while time.time() - start_time < timeout:
            try:
                history = client.get_history(prompt_id)
                if prompt_id in history:
                    prompt_data = history[prompt_id]
                    outputs = prompt_data.get("outputs", {})
                    
                    result = {
                        "prompt_id": prompt_id,
                        "status": "completed",
                        "outputs": outputs,
                        "files": extract_comfyui_output_files(outputs),
                    }
                    break
                time.sleep(2)
            except Exception as e:
                logger.warning(f"Polling error: {e}")
                time.sleep(2)
        
        if not result:
            raise TimeoutError(f"ComfyUI execution timed out after {timeout} seconds")
        
        # Extract output file information
        output_files = result.get("files") or []
        if output_files:
            output_info = output_files[0]
            filename = output_info.get("filename")
            subfolder = output_info.get("subfolder", "")
            fullpath = output_info.get("fullpath")

            if not filename:
                raise Exception("Output file has no filename")

            if fullpath and os.path.exists(fullpath):
                return {
                    "filename": filename,
                    "subfolder": subfolder,
                }

            if comfyui_path and os.path.exists(comfyui_path):
                comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
                if subfolder:
                    comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)

                source_path = os.path.join(comfyui_output_dir, filename)

                if os.path.exists(source_path):
                    return {
                        "filename": filename,
                        "subfolder": subfolder,
                    }
                raise Exception(f"ComfyUI output file not found at {source_path}")

            raise Exception(
                "ComfyUI path not configured. Please set ComfyUI folder path in settings. "
                "Go to Settings page and click 'Select ComfyUI Folder'."
            )
        else:
            raise Exception(f"No output generated. Result structure: {result}")
            
    except Exception as e:
        logger.error(f"Error in get_comfyui_result: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise e
