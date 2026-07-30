"""
Text-to-video workflow execution.

Provides execution logic for text-to-video workflows:
- Single clip generation
- Multi-clip generation with concatenation
"""

import os
import json
import logging
import tempfile
from typing import Dict, Optional, List
from datetime import datetime

import requests

from ai_agent import generate_prompts

logger = logging.getLogger(__name__)
from executors.utils import (
    check_cancellation,
    is_comfyui_connection_error,
    get_workflow_server_url,
    build_generation_data,
    update_state_on_error,
    update_state_on_completion,
)
from executors.polling import poll_for_completion
from executors.video_utils import (
    download_clip_to_temp,
    concatenate_videos,
    cleanup_temp_files,
    copy_video_to_output_folder,
    resolve_comfyui_video_path_from_prompt,
)


def execute_text_to_video_workflow(
    workflow_id: str,
    concept: str,
    video_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    numberOfClips: int = 1,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
    user_id: Optional[str] = None,
    auto_upload_to_youtube: bool = False,
) -> Dict:
    """
    Execute a text-to-video workflow.
    
    Generates prompts using AI, then executes video generation via ComfyUI.
    Supports both single-clip and multi-clip workflows.
    
    Args:
        workflow_id: Unique workflow identifier.
        concept: The concept/theme for prompt generation.
        video_workflow: Video workflow configuration.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Output folder for final videos.
        schedule_minutes: Minutes until next scheduled execution.
        numberOfClips: Number of clips to generate.
        advanced_settings: Optional advanced generation settings.
        update_state_callback: Callback to update workflow state.
        get_state_callback: Callback to get workflow state.
        user_id: Optional user ID for tracking.
        
    Returns:
        Dict with success status and execution details.
    """
    try:
        # Import prompt history functions from services
        from services.prompt_history_service import get_relevant_prompts, save_prompt_history
        
        # Update state: Phase 1 - Generating prompts with OpenAI
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "generating_prompts",
                "executionProgress": 10
            })
        
        # Get relevant prompts and summaries from memory using embeddings
        previous_prompts, previous_summaries = get_relevant_prompts(
            workflow_id, concept, limit=5, user_id=user_id or ""
        )
        
        # Update progress: Analyzing previous prompts
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionProgress": 20
            })
        
        # Get prompts from AI agent (with memory context)
        prompts = generate_prompts(
            concept, 
            numberOfClips, 
            previous_prompts=previous_prompts if previous_prompts else None,
            previous_summaries=previous_summaries if previous_summaries else None,
            user_id=user_id
        )
        
        # Update progress: Prompts generated
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionProgress": 30
            })
        
        # Save new prompts to history (non-fatal: do not block ComfyUI on API/DB errors)
        try:
            save_prompt_history(
                workflow_id,
                prompts,
                concept,
                user_id=user_id or "",
                workflow_kind="text_to_video",
                output_destination="youtube" if auto_upload_to_youtube else "local",
            )
        except Exception as save_err:
            logger.warning(
                "Failed to save prompt history (continuing to ComfyUI): workflow_id=%s, error=%s",
                workflow_id, save_err,
                exc_info=True,
            )
        
        # Check for cancellation after phase 1
        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False
                })
            return {
                "success": False,
                "error": "Workflow execution was cancelled during phase 1 (prompt generation)",
                "workflow_id": workflow_id,
                "cancelled": True
            }
        
        # Update state: Phase 2 - Starting ComfyUI execution
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "executing_comfyui",
                "executionProgress": 35
            })
        
        # Route to single or multi-clip execution
        if numberOfClips == 1:
            return execute_single_text_to_video_clip(
                workflow_id=workflow_id,
                prompt=prompts[0],
                video_workflow=video_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                advanced_settings=advanced_settings or {},
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
                auto_upload_to_youtube=auto_upload_to_youtube,
            )
        else:
            return execute_multi_clip_text_to_video(
                workflow_id=workflow_id,
                prompts=prompts,
                video_workflow=video_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                advanced_settings=advanced_settings or {},
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
                auto_upload_to_youtube=auto_upload_to_youtube,
            )
    
    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e


def execute_single_text_to_video_clip(
    workflow_id: str,
    prompt: str,
    video_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
    auto_upload_to_youtube: bool = False,
) -> Dict:
    """
    Execute a single text-to-video clip generation.
    
    Args:
        workflow_id: Unique workflow identifier.
        prompt: The prompt for video generation.
        video_workflow: Video workflow configuration.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Output folder for final video.
        schedule_minutes: Minutes until next scheduled execution.
        advanced_settings: Optional advanced generation settings.
        update_state_callback: Callback to update workflow state.
        get_state_callback: Callback to get workflow state.
        
    Returns:
        Dict with success status and execution details.
    """
    try:
        advanced_settings = advanced_settings or {}
        server_url = get_workflow_server_url()
        
        # Build request data
        files = {
            'workflow_file': (
                video_workflow.get('fileName', 'workflow.json'), 
                json.dumps(video_workflow.get('json', {})), 
                'application/json'
            )
        }
        data = build_generation_data(prompt, comfyui_url, advanced_settings, is_video=True)
        
        # Queue video generation
        try:
            response = requests.post(
                f'{server_url}/generate_video',
                files=files,
                data=data,
                timeout=30
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to start video generation: {response.status_code}")
            
            result = response.json()
            if not result.get('success'):
                if result.get('isComfyUIOffline'):
                    return {
                        "success": False,
                        "error": result.get('error', 'ComfyUI server is not running'),
                        "workflow_id": workflow_id,
                        "isComfyUIOffline": True
                    }
                raise Exception(f"Video generation failed: {result.get('error', 'Unknown error')}")
                
        except requests.exceptions.RequestException as e:
            is_offline = is_comfyui_connection_error(e)
            if is_offline:
                return {
                    "success": False,
                    "error": f"ComfyUI server is not running: {str(e)}",
                    "workflow_id": workflow_id,
                    "isComfyUIOffline": True
                }
            raise
        
        prompt_id = result.get('prompt_id')
        
        # Update state with prompt_id
        if update_state_callback:
            update_state_callback(workflow_id, {
                "lastPromptId": prompt_id,
                "executionPhase": "executing_comfyui",
                "executionProgress": 40
            })
        
        # Poll for completion
        poll_for_completion(
            prompt_id,
            comfyui_url,
            workflow_id=workflow_id,
            get_state_callback=get_state_callback,
            update_state_callback=update_state_callback
        )
        
        # Check for cancellation after polling
        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False
                })
            return {
                "success": False,
                "error": "Workflow execution was cancelled",
                "workflow_id": workflow_id,
                "cancelled": True
            }
        
        final_output_path = None
        delete_final_output_after_upload = False
        if auto_upload_to_youtube:
            final_output_path = resolve_comfyui_video_path_from_prompt(
                prompt_id=prompt_id,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
            )
            if not final_output_path:
                logger.warning(
                    "Could not resolve ComfyUI output path for YouTube upload "
                    "(workflow_id=%s, prompt_id=%s)",
                    workflow_id,
                    prompt_id,
                )
        elif output_folder:
            final_output_path = copy_video_to_output_folder(
                prompt_id=prompt_id,
                workflow_id=workflow_id,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
            )

        # Update state after completion
        update_state_on_completion(
            update_state_callback,
            get_state_callback,
            workflow_id,
            schedule_minutes,
        )

        return {
            "success": True,
            "workflow_id": workflow_id,
            "prompt_id": prompt_id,
            "final_output_path": final_output_path,
            "delete_final_output_after_upload": delete_final_output_after_upload,
            "message": "Text-to-video workflow completed successfully",
        }
    
    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e


def execute_multi_clip_text_to_video(
    workflow_id: str,
    prompts: List[str],
    video_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
    auto_upload_to_youtube: bool = False,
) -> Dict:
    """
    Execute multiple text-to-video clips sequentially, then concatenate.
    
    Args:
        workflow_id: Unique workflow identifier.
        prompts: List of prompts for each clip.
        video_workflow: Video workflow configuration.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Output folder for final concatenated video.
        schedule_minutes: Minutes until next scheduled execution.
        advanced_settings: Optional advanced generation settings.
        update_state_callback: Callback to update workflow state.
        get_state_callback: Callback to get workflow state.
        
    Returns:
        Dict with success status and execution details.
    """
    temp_dir = None
    clip_paths = []
    staging_youtube_concat_path = None
    advanced_settings = advanced_settings or {}
    server_url = get_workflow_server_url()
    
    try:
        # Create temporary directory for intermediate clips
        temp_dir = tempfile.mkdtemp(prefix=f'workflow_{workflow_id}_')
        
        # Generate clips sequentially
        for clip_index, prompt in enumerate(prompts, start=1):
            logger.info(f"Generating clip {clip_index}/{len(prompts)}: {prompt[:50]}...")
            
            # Build request data
            files = {
                'workflow_file': (
                    video_workflow.get('fileName', 'workflow.json'), 
                    json.dumps(video_workflow.get('json', {})), 
                    'application/json'
                )
            }
            data = build_generation_data(prompt, comfyui_url, advanced_settings, is_video=True)
            
            # Queue video generation
            try:
                response = requests.post(
                    f'{server_url}/generate_video',
                    files=files,
                    data=data,
                    timeout=30
                )
                
                if response.status_code != 200:
                    raise Exception(f"Failed to start video generation for clip {clip_index}: {response.status_code}")
                
                result = response.json()
                if not result.get('success'):
                    if result.get('isComfyUIOffline'):
                        return {
                            "success": False,
                            "error": result.get('error', 'ComfyUI server is not running'),
                            "workflow_id": workflow_id,
                            "isComfyUIOffline": True
                        }
                    raise Exception(f"Video generation failed for clip {clip_index}: {result.get('error', 'Unknown error')}")
                    
            except requests.exceptions.RequestException as e:
                is_offline = is_comfyui_connection_error(e)
                if is_offline:
                    return {
                        "success": False,
                        "error": f"ComfyUI server is not running: {str(e)}",
                        "workflow_id": workflow_id,
                        "isComfyUIOffline": True
                    }
                raise
            
            prompt_id = result.get('prompt_id')
            
            # Update state with prompt_id
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "lastPromptId": prompt_id
                })
            
            # Poll for completion
            poll_for_completion(
                prompt_id,
                comfyui_url,
                workflow_id=workflow_id,
                get_state_callback=get_state_callback,
                update_state_callback=update_state_callback
            )
            
            # Check for cancellation after polling
            if check_cancellation(workflow_id, get_state_callback):
                if update_state_callback:
                    update_state_callback(workflow_id, {
                        "isRunning": False,
                        "cancelled": False
                    })
                raise Exception("Workflow execution was cancelled")
            
            # Download clip to temp directory
            clip_path = download_clip_to_temp(
                prompt_id=prompt_id,
                workflow_id=workflow_id,
                clip_index=clip_index,
                temp_dir=temp_dir,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path
            )
            
            clip_paths.append(clip_path)
            logger.info(f"Clip {clip_index}/{len(prompts)} completed: {clip_path}")
        
        final_output_path = None
        delete_final_output_after_upload = False
        if auto_upload_to_youtube:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            file_ext = os.path.splitext(clip_paths[0])[1] if clip_paths else ".mp4"
            fd, concat_path = tempfile.mkstemp(
                prefix=f"youtube_upload_{workflow_id}_{timestamp}_",
                suffix=file_ext or ".mp4",
            )
            os.close(fd)
            staging_youtube_concat_path = concat_path
            final_output_path = concat_path
            delete_final_output_after_upload = True
            logger.info(
                "Concatenating %s clips into temp file for YouTube upload: %s",
                len(clip_paths),
                final_output_path,
            )
            concatenate_videos(clip_paths, final_output_path)
            logger.info("Successfully concatenated videos for YouTube upload")
        elif output_folder:
            os.makedirs(output_folder, exist_ok=True)
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            file_ext = os.path.splitext(clip_paths[0])[1] if clip_paths else '.mp4'
            output_filename = f"{timestamp}_{workflow_id[:8]}{file_ext}"
            final_output_path = os.path.join(output_folder, output_filename)

            logger.info(f"Concatenating {len(clip_paths)} clips into {final_output_path}")
            concatenate_videos(clip_paths, final_output_path)
            logger.info(f"Successfully concatenated videos to {final_output_path}")

        # Clean up intermediate files
        cleanup_temp_files(clip_paths, temp_dir)
        
        # Update state after completion
        update_state_on_completion(
            update_state_callback, 
            get_state_callback, 
            workflow_id, 
            schedule_minutes
        )
        
        return {
            "success": True,
            "workflow_id": workflow_id,
            "num_clips": len(prompts),
            "final_output_path": final_output_path,
            "delete_final_output_after_upload": delete_final_output_after_upload,
            "message": f"Multi-clip text-to-video workflow completed successfully ({len(prompts)} clips)",
        }
    
    except Exception as e:
        if staging_youtube_concat_path and os.path.isfile(staging_youtube_concat_path):
            try:
                os.remove(staging_youtube_concat_path)
            except OSError:
                pass
        cleanup_temp_files(clip_paths, temp_dir)
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e
