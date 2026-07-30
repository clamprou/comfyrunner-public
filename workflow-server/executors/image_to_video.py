"""
Image-to-video workflow execution.

Provides execution logic for image-to-video workflows:
- Single clip generation (image -> video)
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


def execute_image_to_video_workflow(
    workflow_id: str,
    concept: str,
    image_workflow: Dict,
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
    Execute an image-to-video workflow (generate image first, then video).
    
    Args:
        workflow_id: Unique workflow identifier.
        concept: The concept/theme for generation.
        image_workflow: Image workflow configuration.
        video_workflow: Video workflow configuration.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Output folder for final videos.
        schedule_minutes: Minutes until next scheduled execution.
        numberOfClips: Number of video clips to generate from the image.
        advanced_settings: Optional advanced generation settings.
        update_state_callback: Callback to update workflow state.
        get_state_callback: Callback to get workflow state.
        user_id: Optional user ID for tracking.
        
    Returns:
        Dict with success status and execution details.
    """
    try:
        # Import prompt history functions from services
        from services.prompt_history_service import get_recent_prompts, save_prompt_history
        
        # Get previous prompts from memory
        previous_prompts = get_recent_prompts(workflow_id, limit=20, user_id=user_id or "")
        
        # Get prompts from AI agent for video generation
        prompts = generate_prompts(
            concept, 
            numberOfClips, 
            previous_prompts=previous_prompts if previous_prompts else None, 
            user_id=user_id
        )
        
        # Save new prompts to history (non-fatal: do not block ComfyUI on API/DB errors)
        try:
            save_prompt_history(
                workflow_id,
                prompts,
                concept,
                user_id=user_id or "",
                workflow_kind="image_to_video",
                output_destination="youtube" if auto_upload_to_youtube else "local",
            )
        except Exception as save_err:
            logger.warning(
                "Failed to save prompt history (continuing to ComfyUI): workflow_id=%s, error=%s",
                workflow_id, save_err,
                exc_info=True,
            )
        
        # Route to single or multi-clip execution
        if numberOfClips == 1:
            return execute_single_image_to_video_clip(
                workflow_id=workflow_id,
                concept=concept,
                prompt=prompts[0],
                image_workflow=image_workflow,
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
            return execute_multi_clip_image_to_video(
                workflow_id=workflow_id,
                concept=concept,
                prompts=prompts,
                image_workflow=image_workflow,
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


def execute_single_image_to_video_clip(
    workflow_id: str,
    concept: str,
    prompt: str,
    image_workflow: Dict,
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
    Execute a single image-to-video clip (generate image, then video from image).
    
    Args:
        workflow_id: Unique workflow identifier.
        concept: The concept for image generation.
        prompt: The prompt for video generation.
        image_workflow: Image workflow configuration.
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
        
        # --- Step 1: Generate image ---
        image_files = {
            'workflow_file': (
                image_workflow.get('fileName', 'image_workflow.json'), 
                json.dumps(image_workflow.get('json', {})), 
                'application/json'
            )
        }
        image_data = {
            'prompt': concept,
            'comfyui_url': comfyui_url
        }
        
        response = requests.post(
            f'{server_url}/generate_image',
            files=image_files,
            data=image_data,
            timeout=30
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to start image generation: {response.status_code}")
        
        result = response.json()
        if not result.get('success'):
            raise Exception(f"Image generation failed: {result.get('error', 'Unknown error')}")
        
        image_prompt_id = result.get('prompt_id')
        
        # Update progress
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "executing_comfyui",
                "executionProgress": 40
            })
        
        # Poll for image completion
        poll_for_completion(
            image_prompt_id,
            comfyui_url,
            workflow_id=workflow_id,
            get_state_callback=get_state_callback,
            update_state_callback=update_state_callback
        )
        
        # Check for cancellation
        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False
                })
            raise Exception("Workflow execution was cancelled")
        
        # Get image result
        result_response = requests.get(
            f'{server_url}/result/{image_prompt_id}',
            params={
                'comfyui_url': comfyui_url,
                'comfyui_path': comfyui_path or ''
            },
            timeout=30
        )
        
        if result_response.status_code != 200:
            raise Exception(f"Failed to get image result: {result_response.status_code}")
        
        image_result = result_response.json()
        if not image_result.get('success'):
            raise Exception(f"Failed to get image result: {image_result.get('error', 'Unknown error')}")
        
        # Download the generated image
        image_filename = image_result.get('filename')
        image_subfolder = image_result.get('subfolder', '')
        
        if not image_filename:
            raise Exception("No image filename returned")
        
        image_response = requests.get(
            f'{server_url}/comfyui-file',
            params={
                'filename': image_filename,
                'subfolder': image_subfolder,
                'comfyui_path': comfyui_path or ''
            },
            timeout=60
        )
        if image_response.status_code != 200:
            raise Exception(f"Failed to download generated image: {image_response.status_code}")
        
        image_data_bytes = image_response.content
        
        # --- Step 2: Generate video from image ---
        video_files = {
            'workflow_file': (
                video_workflow.get('fileName', 'video_workflow.json'), 
                json.dumps(video_workflow.get('json', {})), 
                'application/json'
            ),
            'image_file': (image_filename, image_data_bytes, 'image/png')
        }
        video_form_data = {
            'comfyui_url': comfyui_url,
            'comfyui_path': comfyui_path or ''
        }
        
        # Add advanced settings (no width/height for image-to-video)
        if advanced_settings.get('negativePrompt'):
            video_form_data['negative_prompt'] = advanced_settings['negativePrompt']
        if advanced_settings.get('fps'):
            video_form_data['fps'] = advanced_settings['fps']
        if advanced_settings.get('steps'):
            video_form_data['steps'] = advanced_settings['steps']
        if advanced_settings.get('length'):
            video_form_data['length'] = advanced_settings['length']
        if advanced_settings.get('seed'):
            video_form_data['seed'] = advanced_settings['seed']
        
        try:
            video_response = requests.post(
                f'{server_url}/generate_image_to_video',
                files=video_files,
                data=video_form_data,
                timeout=30
            )
            
            if video_response.status_code != 200:
                raise Exception(f"Failed to start video generation: {video_response.status_code}")
            
            video_result = video_response.json()
            if not video_result.get('success'):
                if video_result.get('isComfyUIOffline'):
                    return {
                        "success": False,
                        "error": video_result.get('error', 'ComfyUI server is not running'),
                        "workflow_id": workflow_id,
                        "isComfyUIOffline": True
                    }
                raise Exception(f"Video generation failed: {video_result.get('error', 'Unknown error')}")
                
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
        
        video_prompt_id = video_result.get('prompt_id')
        
        # Update state
        if update_state_callback:
            update_state_callback(workflow_id, {
                "lastPromptId": video_prompt_id,
                "executionPhase": "executing_comfyui",
                "executionProgress": 40
            })
        
        # Poll for video completion
        poll_for_completion(
            video_prompt_id,
            comfyui_url,
            workflow_id=workflow_id,
            get_state_callback=get_state_callback,
            update_state_callback=update_state_callback
        )
        
        final_output_path = None
        delete_final_output_after_upload = False
        if auto_upload_to_youtube:
            final_output_path = resolve_comfyui_video_path_from_prompt(
                prompt_id=video_prompt_id,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
            )
            if not final_output_path:
                logger.warning(
                    "Could not resolve ComfyUI output path for YouTube upload "
                    "(workflow_id=%s, video_prompt_id=%s)",
                    workflow_id,
                    video_prompt_id,
                )
        elif output_folder:
            final_output_path = copy_video_to_output_folder(
                prompt_id=video_prompt_id,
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
            "image_prompt_id": image_prompt_id,
            "video_prompt_id": video_prompt_id,
            "final_output_path": final_output_path,
            "delete_final_output_after_upload": delete_final_output_after_upload,
            "message": "Image-to-video workflow completed successfully",
        }
    
    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e


def execute_multi_clip_image_to_video(
    workflow_id: str,
    concept: str,
    prompts: List[str],
    image_workflow: Dict,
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
    Execute multiple image-to-video clips using one image, then concatenate.
    
    Args:
        workflow_id: Unique workflow identifier.
        concept: The concept for image generation.
        prompts: List of prompts for video generation.
        image_workflow: Image workflow configuration.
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
        # --- Step 1: Generate one image from the base concept ---
        logger.info(f"Generating base image for {len(prompts)} clips...")
        image_files = {
            'workflow_file': (
                image_workflow.get('fileName', 'image_workflow.json'), 
                json.dumps(image_workflow.get('json', {})), 
                'application/json'
            )
        }
        image_data = {
            'prompt': concept,
            'comfyui_url': comfyui_url
        }
        
        response = requests.post(
            f'{server_url}/generate_image',
            files=image_files,
            data=image_data,
            timeout=30
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to start image generation: {response.status_code}")
        
        result = response.json()
        if not result.get('success'):
            raise Exception(f"Image generation failed: {result.get('error', 'Unknown error')}")
        
        image_prompt_id = result.get('prompt_id')
        
        # Update progress
        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "executing_comfyui",
                "executionProgress": 40
            })
        
        # Poll for image completion
        poll_for_completion(
            image_prompt_id,
            comfyui_url,
            workflow_id=workflow_id,
            get_state_callback=get_state_callback,
            update_state_callback=update_state_callback
        )
        
        # Check for cancellation
        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False
                })
            raise Exception("Workflow execution was cancelled")
        
        # Get image result
        result_response = requests.get(
            f'{server_url}/result/{image_prompt_id}',
            params={
                'comfyui_url': comfyui_url,
                'comfyui_path': comfyui_path or ''
            },
            timeout=30
        )
        
        if result_response.status_code != 200:
            raise Exception(f"Failed to get image result: {result_response.status_code}")
        
        image_result = result_response.json()
        if not image_result.get('success'):
            raise Exception(f"Failed to get image result: {image_result.get('error', 'Unknown error')}")
        
        # Download the generated image
        image_filename = image_result.get('filename')
        image_subfolder = image_result.get('subfolder', '')
        
        if not image_filename:
            raise Exception("No image filename returned")
        
        image_response = requests.get(
            f'{server_url}/comfyui-file',
            params={
                'filename': image_filename,
                'subfolder': image_subfolder,
                'comfyui_path': comfyui_path or ''
            },
            timeout=60
        )
        if image_response.status_code != 200:
            raise Exception(f"Failed to download generated image: {image_response.status_code}")
        
        image_data_bytes = image_response.content
        logger.info(f"Base image downloaded: {image_filename}")
        
        # --- Step 2: Generate multiple video clips sequentially ---
        temp_dir = tempfile.mkdtemp(prefix=f'workflow_{workflow_id}_')
        
        for clip_index, prompt in enumerate(prompts, start=1):
            logger.info(f"Generating clip {clip_index}/{len(prompts)}: {prompt[:50]}...")
            
            video_files = {
                'workflow_file': (
                    video_workflow.get('fileName', 'video_workflow.json'), 
                    json.dumps(video_workflow.get('json', {})), 
                    'application/json'
                ),
                'image_file': (image_filename, image_data_bytes, 'image/png')
            }
            video_form_data = {
                'comfyui_url': comfyui_url,
                'comfyui_path': comfyui_path or ''
            }
            
            # Add advanced settings (no width/height for image-to-video)
            if advanced_settings.get('negativePrompt'):
                video_form_data['negative_prompt'] = advanced_settings['negativePrompt']
            if advanced_settings.get('fps'):
                video_form_data['fps'] = advanced_settings['fps']
            if advanced_settings.get('steps'):
                video_form_data['steps'] = advanced_settings['steps']
            if advanced_settings.get('length'):
                video_form_data['length'] = advanced_settings['length']
            if advanced_settings.get('seed'):
                video_form_data['seed'] = advanced_settings['seed']
            
            video_response = requests.post(
                f'{server_url}/generate_image_to_video',
                files=video_files,
                data=video_form_data,
                timeout=30
            )
            
            if video_response.status_code != 200:
                raise Exception(f"Failed to start video generation for clip {clip_index}: {video_response.status_code}")
            
            video_result = video_response.json()
            if not video_result.get('success'):
                raise Exception(f"Video generation failed for clip {clip_index}: {video_result.get('error', 'Unknown error')}")
            
            video_prompt_id = video_result.get('prompt_id')
            
            # Update state
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "lastPromptId": video_prompt_id,
                    "executionPhase": "executing_comfyui",
                    "executionProgress": 40
                })
            
            # Poll for video completion
            poll_for_completion(
                video_prompt_id,
                comfyui_url,
                workflow_id=workflow_id,
                get_state_callback=get_state_callback,
                update_state_callback=update_state_callback
            )
            
            # Download clip to temp directory
            clip_path = download_clip_to_temp(
                prompt_id=video_prompt_id,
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
            "image_prompt_id": image_prompt_id,
            "num_clips": len(prompts),
            "final_output_path": final_output_path,
            "delete_final_output_after_upload": delete_final_output_after_upload,
            "message": f"Multi-clip image-to-video workflow completed successfully ({len(prompts)} clips)",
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
