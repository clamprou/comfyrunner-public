"""
Video utility functions.

Provides video-related utilities:
- Downloading clips to temporary storage
- Video concatenation via FFMPEG
- Temporary file cleanup
- Copying videos to output folder
"""

import os
import logging
import shutil
import subprocess
from typing import List, Optional
from datetime import datetime

import requests

from executors.utils import get_workflow_server_url

logger = logging.getLogger(__name__)


def download_clip_to_temp(
    prompt_id: str,
    workflow_id: str,
    clip_index: int,
    temp_dir: str,
    comfyui_url: str,
    comfyui_path: Optional[str]
) -> str:
    """
    Download a generated video clip to temporary directory.
    
    Args:
        prompt_id: ComfyUI prompt ID for the completed video.
        workflow_id: Workflow identifier.
        clip_index: Index of the clip (1-based).
        temp_dir: Temporary directory to store the clip.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
    
    Returns:
        Path to the downloaded clip file.
        
    Raises:
        Exception: If download fails or file not found.
    """
    server_url = get_workflow_server_url()
    
    # Get the result from the backend
    result_response = requests.get(
        f'{server_url}/result/{prompt_id}',
        params={
            'comfyui_url': comfyui_url,
            'comfyui_path': comfyui_path or ''
        },
        timeout=30
    )
    
    if result_response.status_code != 200:
        raise Exception(f"Failed to get result for prompt {prompt_id}: {result_response.status_code}")
    
    result = result_response.json()
    if not result.get('success'):
        raise Exception(f"Failed to get result for prompt {prompt_id}: {result.get('error', 'Unknown error')}")
    
    filename = result.get('filename')
    subfolder = result.get('subfolder', '')
    
    if not filename:
        raise Exception(f"No filename in result for prompt {prompt_id}")
    
    # Construct source path in ComfyUI output directory
    if not comfyui_path or not os.path.exists(comfyui_path):
        raise Exception(f"ComfyUI path not configured or invalid: {comfyui_path}")
    
    comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
    if subfolder:
        comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)
    
    source_path = os.path.join(comfyui_output_dir, filename)
    
    if not os.path.exists(source_path):
        raise Exception(f"Video file not found at {source_path}")
    
    # Create output filename for clip
    file_ext = os.path.splitext(filename)[1]
    clip_filename = f"clip_{clip_index:03d}{file_ext}"
    dest_path = os.path.join(temp_dir, clip_filename)
    
    # Copy file to temp directory
    shutil.copy2(source_path, dest_path)
    
    return dest_path


def concatenate_videos(video_paths: List[str], output_path: str) -> None:
    """
    Concatenate multiple video files using FFMPEG.
    
    Args:
        video_paths: List of paths to video files to concatenate.
        output_path: Path where the concatenated video should be saved.
    
    Raises:
        Exception: If FFMPEG is not found or concatenation fails.
    """
    if not video_paths:
        raise Exception("No video files to concatenate")
    
    # Check if FFMPEG is available
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise Exception("FFMPEG not found. Please install FFMPEG and ensure it's in your system PATH.")
    
    # Create a temporary file list for FFMPEG concat demuxer
    concat_file = output_path + '.concat.txt'
    try:
        with open(concat_file, 'w', encoding='utf-8') as f:
            for video_path in video_paths:
                # Escape single quotes and use absolute path
                abs_path = os.path.abspath(video_path).replace("'", "'\\''")
                f.write(f"file '{abs_path}'\n")
        
        # Run FFMPEG concat command
        cmd = [
            'ffmpeg',
            '-f', 'concat',
            '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            '-y',  # Overwrite output file if it exists
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        # Verify output file was created
        if not os.path.exists(output_path):
            raise Exception(f"FFMPEG concatenation completed but output file not found: {output_path}")
        
    finally:
        # Clean up concat file
        if os.path.exists(concat_file):
            try:
                os.remove(concat_file)
            except Exception:
                pass


def cleanup_temp_files(clip_paths: List[str], temp_dir: Optional[str]) -> None:
    """
    Clean up temporary files and directory.
    
    Args:
        clip_paths: List of clip file paths to delete.
        temp_dir: Temporary directory to remove.
    """
    try:
        # Delete individual clip files
        for clip_path in clip_paths:
            if clip_path and os.path.exists(clip_path):
                try:
                    os.remove(clip_path)
                except Exception as e:
                    logger.warning(f"Failed to delete clip file {clip_path}: {e}")
        
        # Remove temporary directory if it's empty
        if temp_dir and os.path.exists(temp_dir):
            try:
                os.rmdir(temp_dir)
            except Exception as e:
                logger.warning(f"Failed to remove temp directory {temp_dir}: {e}")
    except Exception as e:
        logger.warning(f"Error during cleanup: {e}")


def copy_video_to_output_folder(
    prompt_id: str,
    workflow_id: str,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str]
) -> Optional[str]:
    """
    Copy the generated video from ComfyUI output to user-specified folder.
    
    Args:
        prompt_id: ComfyUI prompt ID for the completed video.
        workflow_id: Workflow identifier for filename generation.
        comfyui_url: ComfyUI server URL.
        comfyui_path: Path to ComfyUI installation.
        output_folder: Path to folder where video should be saved.
    """
    if not output_folder:
        return None
    
    server_url = get_workflow_server_url()
    
    try:
        # Get the result from the backend
        result_response = requests.get(
            f'{server_url}/result/{prompt_id}',
            params={
                'comfyui_url': comfyui_url,
                'comfyui_path': comfyui_path or ''
            },
            timeout=30
        )
        
        if result_response.status_code != 200:
            logger.warning(f"Failed to get result for prompt {prompt_id}: {result_response.status_code}")
            return None
        
        result = result_response.json()
        if not result.get('success'):
            logger.warning(f"Failed to get result for prompt {prompt_id}: {result.get('error', 'Unknown error')}")
            return None
        
        filename = result.get('filename')
        subfolder = result.get('subfolder', '')
        
        if not filename:
            logger.warning(f"No filename in result for prompt {prompt_id}")
            return None
        
        # Construct source path in ComfyUI output directory
        if not comfyui_path or not os.path.exists(comfyui_path):
            logger.warning(f"ComfyUI path not configured or invalid: {comfyui_path}")
            return None
        
        comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
        if subfolder:
            comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)
        
        source_path = os.path.join(comfyui_output_dir, filename)
        
        if not os.path.exists(source_path):
            logger.warning(f"Video file not found at {source_path}")
            return None
        
        # Create output folder if it doesn't exist
        os.makedirs(output_folder, exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        file_ext = os.path.splitext(filename)[1]
        output_filename = f"{timestamp}_{workflow_id[:8]}{file_ext}"
        dest_path = os.path.join(output_folder, output_filename)
        
        # Copy file to output folder
        shutil.copy2(source_path, dest_path)
        logger.info(f"Successfully copied video to {dest_path}")
        return dest_path
        
    except Exception as e:
        logger.error(f"Error copying video to output folder: {str(e)}")
        # Don't raise - workflow should still be considered successful
        return None


def copy_image_to_output_folder(
    prompt_id: str,
    workflow_id: str,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    image_index: Optional[int] = None,
) -> Optional[str]:
    """
    Copy the generated image from ComfyUI output to user-specified folder.
    """
    if not output_folder:
        return None

    server_url = get_workflow_server_url()

    try:
        result_response = requests.get(
            f'{server_url}/result/{prompt_id}',
            params={
                'comfyui_url': comfyui_url,
                'comfyui_path': comfyui_path or ''
            },
            timeout=30
        )

        if result_response.status_code != 200:
            logger.warning(f"Failed to get result for prompt {prompt_id}: {result_response.status_code}")
            return None

        result = result_response.json()
        if not result.get('success'):
            logger.warning(f"Failed to get result for prompt {prompt_id}: {result.get('error', 'Unknown error')}")
            return None

        filename = result.get('filename')
        subfolder = result.get('subfolder', '')

        if not filename:
            logger.warning(f"No filename in result for prompt {prompt_id}")
            return None

        if not comfyui_path or not os.path.exists(comfyui_path):
            logger.warning(f"ComfyUI path not configured or invalid: {comfyui_path}")
            return None

        comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
        if subfolder:
            comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)

        source_path = os.path.join(comfyui_output_dir, filename)

        if not os.path.exists(source_path):
            logger.warning(f"Image file not found at {source_path}")
            return None

        os.makedirs(output_folder, exist_ok=True)

        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        file_ext = os.path.splitext(filename)[1]
        index_suffix = f"_img_{image_index:03d}" if image_index is not None else ""
        output_filename = f"{timestamp}_{workflow_id[:8]}{index_suffix}{file_ext}"
        dest_path = os.path.join(output_folder, output_filename)

        shutil.copy2(source_path, dest_path)
        logger.info(f"Successfully copied image to {dest_path}")
        return dest_path

    except Exception as e:
        logger.error(f"Error copying image to output folder: {str(e)}")
        return None


def resolve_comfyui_video_path_from_prompt(
    prompt_id: str,
    comfyui_url: str,
    comfyui_path: Optional[str],
) -> Optional[str]:
    """
    Return absolute path to the generated video in ComfyUI's output directory
    (no copy to the user's AI Workflows output folder).
    """
    if not comfyui_path or not os.path.exists(comfyui_path):
        logger.warning("ComfyUI path not configured or invalid; cannot resolve video path")
        return None

    server_url = get_workflow_server_url()
    try:
        result_response = requests.get(
            f"{server_url}/result/{prompt_id}",
            params={
                "comfyui_url": comfyui_url,
                "comfyui_path": comfyui_path or "",
            },
            timeout=30,
        )
        if result_response.status_code != 200:
            logger.warning(
                "Failed to get result for prompt %s: %s",
                prompt_id,
                result_response.status_code,
            )
            return None
        result = result_response.json()
        if not result.get("success"):
            logger.warning(
                "Failed to get result for prompt %s: %s",
                prompt_id,
                result.get("error", "Unknown error"),
            )
            return None

        filename = result.get("filename")
        subfolder = result.get("subfolder", "")
        if not filename:
            logger.warning("No filename in result for prompt %s", prompt_id)
            return None

        comfyui_output_dir = os.path.join(comfyui_path, "ComfyUI", "output")
        if subfolder:
            comfyui_output_dir = os.path.join(comfyui_output_dir, subfolder)

        source_path = os.path.join(comfyui_output_dir, filename)
        if not os.path.exists(source_path):
            logger.warning("Video file not found at %s", source_path)
            return None
        return os.path.abspath(source_path)
    except Exception as e:
        logger.error("Error resolving ComfyUI video path: %s", e)
        return None


def safe_unlink_ephemeral_upload(final_path: Optional[str], delete_after: bool) -> None:
    """Best-effort delete of tempfile used only for upload (multi-clip + YouTube)."""
    if not delete_after or not final_path:
        return
    try:
        if os.path.isfile(final_path):
            os.remove(final_path)
            logger.info("Removed ephemeral upload file %s", final_path)
    except OSError as e:
        logger.warning("Could not remove ephemeral upload file %s: %s", final_path, e)
