"""
Workflow Executor - Main Entry Point
=====================================
Handles execution of text-to-video, image-to-video, and text-to-image workflows via ComfyUI.
Supports multi-clip workflows with FFMPEG concatenation.

This module serves as the main entry point and provides backward compatibility.
The actual implementation is split across the executors package:
- executors/utils.py - Utility functions
- executors/polling.py - ComfyUI polling
- executors/video_utils.py - Video concatenation, download, cleanup
- executors/text_to_video.py - Text-to-video execution
- executors/image_to_video.py - Image-to-video execution
- executors/text_to_image.py - Text-to-image execution
"""

from typing import Dict, Optional
from datetime import datetime

# Import from executors package
from executors.utils import (
    check_cancellation as _check_cancellation,
    is_comfyui_connection_error as _is_comfyui_connection_error,
    get_workflow_server_url as _get_workflow_server_url,
    build_generation_data as _build_generation_data,
    update_state_on_error as _update_state_on_error,
    update_state_on_completion as _update_state_on_completion,
    apply_execution_failure_from_result as _apply_execution_failure_from_result,
)
from executors.polling import poll_for_completion as _poll_for_completion
from executors.video_utils import (
    download_clip_to_temp as _download_clip_to_temp,
    concatenate_videos as _concatenate_videos,
    cleanup_temp_files as _cleanup_temp_files,
    copy_video_to_output_folder as _copy_video_to_output_folder,
)
from executors.text_to_video import (
    execute_text_to_video_workflow as _execute_text_to_video_workflow,
    execute_single_text_to_video_clip as _execute_single_text_to_video_clip,
    execute_multi_clip_text_to_video as _execute_multi_clip_text_to_video,
)
from executors.image_to_video import (
    execute_image_to_video_workflow as _execute_image_to_video_workflow,
    execute_single_image_to_video_clip as _execute_single_image_to_video_clip,
    execute_multi_clip_image_to_video as _execute_multi_clip_image_to_video,
)
from executors.text_to_image import (
    execute_text_to_image_workflow as _execute_text_to_image_workflow,
    execute_single_text_to_image as _execute_single_text_to_image,
    execute_multi_image_text_to_image as _execute_multi_image_text_to_image,
)


def execute_workflow(
    workflow: Dict,
    workflow_id: str,
    comfyui_url: str = "http://127.0.0.1:8188",
    comfyui_path: Optional[str] = None,
    output_folder: Optional[str] = None,
    update_state_callback=None,
    get_state_callback=None,
    user_id: Optional[str] = None
) -> Dict:
    """
    Execute a workflow based on its type.
    
    This is the main entry point for workflow execution. It determines the
    workflow type and delegates to the appropriate handler.
    
    Args:
        workflow: Workflow data dict with concept, videoWorkflowFile, 
                  imageWorkflowFile, schedule, numberOfClips.
        workflow_id: Unique workflow identifier.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Path to folder where final videos should be saved.
        update_state_callback: Function to call for state updates.
        get_state_callback: Function to get current workflow state.
        user_id: Optional user ID for tracking.
    
    Returns:
        Dict with success status and execution details.
    """
    try:
        # Check if workflow was cancelled before starting
        if get_state_callback:
            state = get_state_callback(workflow_id)
            if state.get('cancelled', False):
                result = {
                    "success": False,
                    "error": "Workflow execution was cancelled",
                    "workflow_id": workflow_id,
                    "cancelled": True,
                }
                _apply_execution_failure_from_result(update_state_callback, workflow_id, result)
                return result
        
        # Determine workflow type from which ComfyUI workflow files are present
        image_workflow = workflow.get('imageWorkflowFile')
        video_workflow = workflow.get('videoWorkflowFile')
        has_image = image_workflow is not None
        has_video = video_workflow is not None
        is_image_to_video = has_image and has_video
        is_text_to_image = has_image and not has_video
        is_text_to_video = has_video and not has_image
        
        # Extract workflow parameters
        concept = workflow.get('concept', '')
        schedule_minutes = workflow.get('schedule', 60)
        numberOfClips = workflow.get('numberOfClips', 1)
        
        # Extract advanced settings
        advanced_settings = {
            'negativePrompt': workflow.get('negativePrompt', ''),
            'width': workflow.get('width', ''),
            'height': workflow.get('height', ''),
            'fps': workflow.get('fps', ''),
            'steps': workflow.get('steps', ''),
            'length': workflow.get('length', ''),
            'seed': workflow.get('seed', '')
        }
        
        # Validate required fields
        if not concept:
            raise Exception("Workflow missing required field: concept")
        
        if not has_image and not has_video:
            raise Exception("Workflow missing required fields: imageWorkflowFile or videoWorkflowFile")
        
        if is_image_to_video and not image_workflow:
            raise Exception("Image-to-video workflow missing imageWorkflowFile")
        
        if is_text_to_video and not video_workflow:
            raise Exception("Text-to-video workflow missing videoWorkflowFile")
        
        if is_text_to_image and not image_workflow:
            raise Exception("Text-to-image workflow missing imageWorkflowFile")
        
        # Update state: set isRunning=True and clear cancelled flag
        if update_state_callback:
            update_state_callback(workflow_id, {
                "isRunning": True,
                "lastExecutionTime": datetime.utcnow().isoformat() + 'Z',
                "cancelled": False,
                "executionPhase": "generating_prompts",
                "executionProgress": 0,
                "lastExecutionError": None,
                "lastExecutionErrorAt": None,
                "lastExecutionIsComfyUIOffline": False,
                "youtubeUploadStatus": None,
                "youtubeUploadError": None,
                "youtubeVideoUrl": None,
                "youtubeUploadedAt": None,
            })
        
        # Route to appropriate workflow handler
        auto_upload_to_youtube = bool(workflow.get("autoUploadToYouTube"))

        if is_image_to_video:
            result = _execute_image_to_video_workflow(
                workflow_id=workflow_id,
                concept=concept,
                image_workflow=image_workflow,
                video_workflow=video_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                numberOfClips=numberOfClips,
                advanced_settings=advanced_settings,
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
                user_id=user_id,
                auto_upload_to_youtube=auto_upload_to_youtube,
            )
        elif is_text_to_image:
            result = _execute_text_to_image_workflow(
                workflow_id=workflow_id,
                concept=concept,
                image_workflow=image_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                numberOfClips=numberOfClips,
                advanced_settings=advanced_settings,
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
                user_id=user_id,
            )
        else:
            result = _execute_text_to_video_workflow(
                workflow_id=workflow_id,
                concept=concept,
                video_workflow=video_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                numberOfClips=numberOfClips,
                advanced_settings=advanced_settings,
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
                user_id=user_id,
                auto_upload_to_youtube=auto_upload_to_youtube,
            )

        if isinstance(result, dict) and result.get("success") is False:
            _apply_execution_failure_from_result(update_state_callback, workflow_id, result)
        return result
    
    except Exception as e:
        _update_state_on_error(update_state_callback, workflow_id, e)
        is_offline = _is_comfyui_connection_error(e)
        return {
            "success": False,
            "error": str(e),
            "workflow_id": workflow_id,
            "isComfyUIOffline": is_offline
        }
