"""
ComfyUI API routes.
"""

import os
import logging
import traceback
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, Response

from config.settings import DEFAULT_COMFYUI_URL
from services.preferences_service import get_preferences
from utils.comfyui_utils import is_comfyui_connection_error
from comfyui_client import ComfyUIClient


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get('/comfyui/test-connection')
def test_comfyui_connection(comfyui_url: Optional[str] = Query(default=None)):
    """Test ComfyUI server connection."""
    try:
        if not comfyui_url:
            prefs = get_preferences()
            comfyui_url = prefs.get('comfyUiServer', DEFAULT_COMFYUI_URL)
        
        client = ComfyUIClient(comfyui_url or DEFAULT_COMFYUI_URL)
        queue_result = client.get_queue()
        
        return {
            "success": True,
            "message": "ComfyUI server is running and accessible",
            "comfyui_url": comfyui_url,
            "queue_info": queue_result
        }
    except Exception as e:
        is_offline = is_comfyui_connection_error(e)
        
        if is_offline:
            user_message = f"ComfyUI server is not running at {comfyui_url or DEFAULT_COMFYUI_URL}. Please start ComfyUI and try again."
        else:
            user_message = "Unable to connect to ComfyUI server. Please check that ComfyUI is running and accessible."
        
        return {
            "success": False,
            "message": user_message,
            "comfyui_url": comfyui_url or DEFAULT_COMFYUI_URL,
            "isComfyUIOffline": is_offline,
            "error": str(e)
        }


@router.get('/comfyui-file')
def get_comfyui_file(
    filename: str = Query(..., description="Filename from ComfyUI output"),
    subfolder: str = Query(default="", description="Subfolder from ComfyUI output"),
    comfyui_path: str = Query(default=None, description="ComfyUI folder path")
):
    """Serve files from ComfyUI output directory."""
    if not comfyui_path:
        return {"error": "ComfyUI path not provided"}
    
    try:
        comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
        if subfolder:
            comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)
        
        file_path = os.path.join(comfyui_output_dir, filename)
        
        logger.debug(f"Serving file from: {file_path}")
        
        if os.path.exists(file_path) and os.path.isfile(file_path):
            if filename.lower().endswith('.mp4') or filename.lower().endswith('.webm'):
                with open(file_path, 'rb') as f:
                    content = f.read()
                return Response(content=content, media_type="video/mp4")
            elif filename.lower().endswith('.png'):
                return FileResponse(file_path, media_type="image/png")
            elif filename.lower().endswith('.jpg') or filename.lower().endswith('.jpeg'):
                return FileResponse(file_path, media_type="image/jpeg")
            else:
                return FileResponse(file_path)
        else:
            logger.warning(f"File not found at: {file_path}")
            return {"error": f"File not found: {file_path}"}
    except Exception as e:
        logger.error(f"Error serving file: {str(e)}")
        traceback.print_exc()
        return {"error": str(e)}
