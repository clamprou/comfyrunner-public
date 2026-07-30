"""
Generation API routes - Image and Video generation.
"""

import json
import uuid
import logging
import traceback
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Query, UploadFile, File, Form

from config.settings import DEFAULT_COMFYUI_URL
from utils.comfyui_utils import (
    is_comfyui_connection_error,
    queue_comfyui_workflow,
    queue_comfyui_image_to_video,
    get_comfyui_result,
)
from utils.param_parser import parse_int_param, parse_float_param
from services.history_service import append_history
from comfyui_client import ComfyUIClient


router = APIRouter()
logger = logging.getLogger(__name__)


@router.post('/generate_image')
async def generate_image(
    workflow_file: UploadFile = File(...),
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    width: str = Form(default=""),
    height: str = Form(default=""),
    steps: str = Form(default=""),
    cfg_scale: str = Form(default=""),
    seed: str = Form(default=""),
    comfyui_url: str = Form(default=DEFAULT_COMFYUI_URL)
):
    """Queue an image generation workflow and return prompt_id immediately."""
    try:
        logger.debug(f"Received parameters: width='{width}', height='{height}', steps='{steps}', cfg_scale='{cfg_scale}', seed='{seed}'")
        
        workflow_content = await workflow_file.read()
        workflow_json = json.loads(workflow_content.decode('utf-8'))
        
        # Parse parameters
        width_int = parse_int_param(width)
        height_int = parse_int_param(height)
        steps_int = parse_int_param(steps)
        cfg_scale_float = parse_float_param(cfg_scale)
        seed_int = parse_int_param(seed)
        
        logger.debug(f"Parsed parameters: width={width_int}, height={height_int}, steps={steps_int}, cfg_scale={cfg_scale_float}, seed={seed_int}")
        
        queue_result = queue_comfyui_workflow(
            workflow_json, 
            prompt, 
            comfyui_url, 
            negative_prompt if negative_prompt else None,
            width_int,
            height_int,
            steps_int,
            cfg_scale_float,
            None,  # fps
            None,  # length
            seed_int
        )
        
        if queue_result.get('success'):
            return {
                'success': True,
                'prompt_id': queue_result['prompt_id'],
                'message': 'Image generation started'
            }
        else:
            return {
                'success': False,
                'error': queue_result.get('error', 'Unknown error'),
                'message': 'Failed to start image generation',
                'isComfyUIOffline': queue_result.get('isComfyUIOffline', False)
            }
        
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        return {
            'success': False,
            'error': str(e),
            'message': 'Failed to start image generation',
            'isComfyUIOffline': is_offline
        }


@router.post('/generate_video')
async def generate_video(
    workflow_file: UploadFile = File(...),
    prompt: str = Form(...),
    negative_prompt: str = Form(default=""),
    width: str = Form(default=""),
    height: str = Form(default=""),
    fps: str = Form(default=""),
    steps: str = Form(default=""),
    length: str = Form(default=""),
    seed: str = Form(default=""),
    comfyui_url: str = Form(default=DEFAULT_COMFYUI_URL)
):
    """Queue a video generation workflow and return prompt_id immediately."""
    try:
        workflow_content = await workflow_file.read()
        workflow_json = json.loads(workflow_content.decode('utf-8'))
        
        # Parse parameters
        width_int = parse_int_param(width)
        height_int = parse_int_param(height)
        fps_int = parse_int_param(fps)
        steps_int = parse_int_param(steps)
        length_int = parse_int_param(length)
        seed_int = parse_int_param(seed)
        
        logger.debug(f"Parsed video parameters: width={width_int}, height={height_int}, fps={fps_int}, steps={steps_int}, length={length_int}, seed={seed_int}")
        
        queue_result = queue_comfyui_workflow(
            workflow_json, 
            prompt, 
            comfyui_url, 
            negative_prompt if negative_prompt else None,
            width_int,
            height_int,
            steps_int,
            None,  # cfg_scale
            fps_int,
            length_int,
            seed_int
        )
        
        if queue_result.get('success'):
            return {
                'success': True,
                'prompt_id': queue_result['prompt_id'],
                'message': 'Video generation started'
            }
        else:
            return {
                'success': False,
                'error': queue_result.get('error', 'Unknown error'),
                'message': 'Failed to start video generation',
                'isComfyUIOffline': queue_result.get('isComfyUIOffline', False)
            }
        
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        return {
            'success': False,
            'error': str(e),
            'message': 'Failed to start video generation',
            'isComfyUIOffline': is_offline
        }


@router.post('/generate_image_to_video')
async def generate_image_to_video(
    workflow_file: UploadFile = File(...),
    image_file: UploadFile = File(...),
    positive_prompt: str = Form(default=""),
    negative_prompt: str = Form(default=""),
    fps: str = Form(default=""),
    steps: str = Form(default=""),
    length: str = Form(default=""),
    seed: str = Form(default=""),
    comfyui_url: str = Form(default=DEFAULT_COMFYUI_URL),
    comfyui_path: str = Form(default=None)
):
    """Queue an image-to-video generation workflow and return prompt_id immediately."""
    try:
        workflow_content = await workflow_file.read()
        workflow_json = json.loads(workflow_content.decode('utf-8'))
        
        image_content = await image_file.read()
        
        # Parse parameters
        fps_int = parse_int_param(fps)
        steps_int = parse_int_param(steps)
        length_int = parse_int_param(length)
        seed_int = parse_int_param(seed)
        
        logger.debug(f"Parsed image-to-video parameters: fps={fps_int}, steps={steps_int}, length={length_int}, seed={seed_int}")
        
        image_filename = image_file.filename or "image.png"
        
        queue_result = queue_comfyui_image_to_video(
            workflow_json, 
            image_content, 
            image_filename, 
            comfyui_url,
            comfyui_path,
            positive_prompt if positive_prompt else None,
            negative_prompt if negative_prompt else None,
            fps_int,
            steps_int,
            length_int,
            seed_int
        )
        
        if queue_result.get('success'):
            return {
                'success': True,
                'prompt_id': queue_result['prompt_id'],
                'message': 'Image-to-video generation started'
            }
        else:
            return {
                'success': False,
                'error': queue_result.get('error', 'Unknown error'),
                'message': 'Failed to start image-to-video generation',
                'isComfyUIOffline': queue_result.get('isComfyUIOffline', False)
            }
        
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        return {
            'success': False,
            'error': str(e),
            'message': 'Failed to start image-to-video generation',
            'isComfyUIOffline': is_offline
        }


@router.get('/status/{prompt_id}')
def get_generation_status(prompt_id: str, comfyui_url: str = Query(default=DEFAULT_COMFYUI_URL)):
    """Get the current status of a generation request."""
    try:
        client = ComfyUIClient(comfyui_url)
        progress_info = client.get_prompt_progress(prompt_id)
        
        if not progress_info or not isinstance(progress_info, dict):
            return {
                'success': False,
                'prompt_id': prompt_id,
                'status': 'error',
                'progress': 0,
                'message': 'Failed to get progress information'
            }
        
        return {
            'success': True,
            'prompt_id': prompt_id,
            'status': progress_info.get('status', 'unknown'),
            'progress': progress_info.get('progress', 0),
            'message': progress_info.get('message', 'Unknown status')
        }
        
    except Exception as e:
        logger.error(f"Error checking status for prompt {prompt_id}: {e}")
        logger.error(traceback.format_exc())
        return {
            'success': False,
            'prompt_id': prompt_id,
            'status': 'error',
            'progress': 0,
            'message': f'Error checking status: {str(e)}'
        }


@router.get('/result/{prompt_id}')
def get_generation_result(
    prompt_id: str, 
    comfyui_url: str = Query(default=DEFAULT_COMFYUI_URL),
    comfyui_path: Optional[str] = Query(default=None)
):
    """Get the result of a completed generation request."""
    try:
        result_info = get_comfyui_result(prompt_id, comfyui_url, comfyui_path)
        logger.debug(f"Result info: {result_info}")
        logger.debug(f"Result info type: {type(result_info)}")
        
        if not isinstance(result_info, dict):
            raise Exception(f"Unexpected result format: {result_info}")
        
        filename = result_info.get("filename")
        subfolder = result_info.get("subfolder", "")
        
        logger.debug(f"Extracted filename: {filename}, subfolder: {subfolder}")
        
        if not filename:
            raise Exception("No filename returned from ComfyUI result")
        
        # Add to history
        item = {
            'id': uuid.uuid4().hex,
            'type': 'generation_result',
            'prompt_id': prompt_id,
            'filename': filename,
            'subfolder': subfolder,
            'createdAt': datetime.utcnow().isoformat() + 'Z',
        }
        append_history(item)
        
        return {
            'success': True,
            'prompt_id': prompt_id,
            'filename': filename,
            'subfolder': subfolder,
            'message': 'Generation completed successfully'
        }
        
    except Exception as e:
        return {
            'success': False,
            'prompt_id': prompt_id,
            'error': str(e),
            'message': 'Failed to get generation result'
        }
