"""
Text-to-image workflow execution.

Provides execution logic for text-to-image workflows:
- Single image generation
- Multi-image generation (separate output files)
"""

import json
import logging
from typing import Dict, Optional, List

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
from executors.video_utils import copy_image_to_output_folder


def execute_text_to_image_workflow(
    workflow_id: str,
    concept: str,
    image_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    numberOfClips: int = 1,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
    user_id: Optional[str] = None,
) -> Dict:
    """
    Execute a text-to-image workflow.

    Generates prompts using AI, then executes image generation via ComfyUI.
    Supports both single-image and multi-image workflows.
    """
    try:
        from services.prompt_history_service import get_relevant_prompts, save_prompt_history

        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "generating_prompts",
                "executionProgress": 10,
            })

        previous_prompts, previous_summaries = get_relevant_prompts(
            workflow_id, concept, limit=5, user_id=user_id or ""
        )

        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionProgress": 20,
            })

        prompts = generate_prompts(
            concept,
            numberOfClips,
            previous_prompts=previous_prompts if previous_prompts else None,
            previous_summaries=previous_summaries if previous_summaries else None,
            user_id=user_id,
        )

        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionProgress": 30,
            })

        try:
            save_prompt_history(
                workflow_id,
                prompts,
                concept,
                user_id=user_id or "",
                workflow_kind="text_to_image",
                output_destination="local",
            )
        except Exception as save_err:
            logger.warning(
                "Failed to save prompt history (continuing to ComfyUI): workflow_id=%s, error=%s",
                workflow_id,
                save_err,
                exc_info=True,
            )

        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False,
                })
            return {
                "success": False,
                "error": "Workflow execution was cancelled during phase 1 (prompt generation)",
                "workflow_id": workflow_id,
                "cancelled": True,
            }

        if update_state_callback:
            update_state_callback(workflow_id, {
                "executionPhase": "executing_comfyui",
                "executionProgress": 35,
            })

        if numberOfClips == 1:
            return execute_single_text_to_image(
                workflow_id=workflow_id,
                prompt=prompts[0],
                image_workflow=image_workflow,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
                schedule_minutes=schedule_minutes,
                advanced_settings=advanced_settings or {},
                update_state_callback=update_state_callback,
                get_state_callback=get_state_callback,
            )

        return execute_multi_image_text_to_image(
            workflow_id=workflow_id,
            prompts=prompts,
            image_workflow=image_workflow,
            comfyui_url=comfyui_url,
            comfyui_path=comfyui_path,
            output_folder=output_folder,
            schedule_minutes=schedule_minutes,
            advanced_settings=advanced_settings or {},
            update_state_callback=update_state_callback,
            get_state_callback=get_state_callback,
        )

    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e


def execute_single_text_to_image(
    workflow_id: str,
    prompt: str,
    image_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
) -> Dict:
    """Execute a single text-to-image generation."""
    try:
        advanced_settings = advanced_settings or {}
        server_url = get_workflow_server_url()

        files = {
            'workflow_file': (
                image_workflow.get('fileName', 'workflow.json'),
                json.dumps(image_workflow.get('json', {})),
                'application/json',
            )
        }
        data = build_generation_data(prompt, comfyui_url, advanced_settings, is_video=False)

        try:
            response = requests.post(
                f'{server_url}/generate_image',
                files=files,
                data=data,
                timeout=30,
            )

            if response.status_code != 200:
                raise Exception(f"Failed to start image generation: {response.status_code}")

            result = response.json()
            if not result.get('success'):
                if result.get('isComfyUIOffline'):
                    return {
                        "success": False,
                        "error": result.get('error', 'ComfyUI server is not running'),
                        "workflow_id": workflow_id,
                        "isComfyUIOffline": True,
                    }
                raise Exception(f"Image generation failed: {result.get('error', 'Unknown error')}")

        except requests.exceptions.RequestException as e:
            is_offline = is_comfyui_connection_error(e)
            if is_offline:
                return {
                    "success": False,
                    "error": f"ComfyUI server is not running: {str(e)}",
                    "workflow_id": workflow_id,
                    "isComfyUIOffline": True,
                }
            raise

        prompt_id = result.get('prompt_id')

        if update_state_callback:
            update_state_callback(workflow_id, {
                "lastPromptId": prompt_id,
                "executionPhase": "executing_comfyui",
                "executionProgress": 40,
            })

        poll_for_completion(
            prompt_id,
            comfyui_url,
            workflow_id=workflow_id,
            get_state_callback=get_state_callback,
            update_state_callback=update_state_callback,
        )

        if check_cancellation(workflow_id, get_state_callback):
            if update_state_callback:
                update_state_callback(workflow_id, {
                    "isRunning": False,
                    "cancelled": False,
                })
            return {
                "success": False,
                "error": "Workflow execution was cancelled",
                "workflow_id": workflow_id,
                "cancelled": True,
            }

        final_output_path = None
        if output_folder:
            final_output_path = copy_image_to_output_folder(
                prompt_id=prompt_id,
                workflow_id=workflow_id,
                comfyui_url=comfyui_url,
                comfyui_path=comfyui_path,
                output_folder=output_folder,
            )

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
            "message": "Text-to-image workflow completed successfully",
        }

    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e


def execute_multi_image_text_to_image(
    workflow_id: str,
    prompts: List[str],
    image_workflow: Dict,
    comfyui_url: str,
    comfyui_path: Optional[str],
    output_folder: Optional[str],
    schedule_minutes: int,
    advanced_settings: Optional[Dict] = None,
    update_state_callback=None,
    get_state_callback=None,
) -> Dict:
    """Execute multiple text-to-image generations sequentially."""
    advanced_settings = advanced_settings or {}
    server_url = get_workflow_server_url()
    output_paths = []

    try:
        for image_index, prompt in enumerate(prompts, start=1):
            logger.info(f"Generating image {image_index}/{len(prompts)}: {prompt[:50]}...")

            files = {
                'workflow_file': (
                    image_workflow.get('fileName', 'workflow.json'),
                    json.dumps(image_workflow.get('json', {})),
                    'application/json',
                )
            }
            data = build_generation_data(prompt, comfyui_url, advanced_settings, is_video=False)

            try:
                response = requests.post(
                    f'{server_url}/generate_image',
                    files=files,
                    data=data,
                    timeout=30,
                )

                if response.status_code != 200:
                    raise Exception(
                        f"Failed to start image generation for image {image_index}: {response.status_code}"
                    )

                result = response.json()
                if not result.get('success'):
                    if result.get('isComfyUIOffline'):
                        return {
                            "success": False,
                            "error": result.get('error', 'ComfyUI server is not running'),
                            "workflow_id": workflow_id,
                            "isComfyUIOffline": True,
                        }
                    raise Exception(
                        f"Image generation failed for image {image_index}: {result.get('error', 'Unknown error')}"
                    )

            except requests.exceptions.RequestException as e:
                is_offline = is_comfyui_connection_error(e)
                if is_offline:
                    return {
                        "success": False,
                        "error": f"ComfyUI server is not running: {str(e)}",
                        "workflow_id": workflow_id,
                        "isComfyUIOffline": True,
                    }
                raise

            prompt_id = result.get('prompt_id')

            if update_state_callback:
                update_state_callback(workflow_id, {
                    "lastPromptId": prompt_id,
                })

            poll_for_completion(
                prompt_id,
                comfyui_url,
                workflow_id=workflow_id,
                get_state_callback=get_state_callback,
                update_state_callback=update_state_callback,
            )

            if check_cancellation(workflow_id, get_state_callback):
                if update_state_callback:
                    update_state_callback(workflow_id, {
                        "isRunning": False,
                        "cancelled": False,
                    })
                raise Exception("Workflow execution was cancelled")

            if output_folder:
                output_path = copy_image_to_output_folder(
                    prompt_id=prompt_id,
                    workflow_id=workflow_id,
                    comfyui_url=comfyui_url,
                    comfyui_path=comfyui_path,
                    output_folder=output_folder,
                    image_index=image_index,
                )
                if output_path:
                    output_paths.append(output_path)
                    logger.info(f"Image {image_index}/{len(prompts)} saved: {output_path}")

        update_state_on_completion(
            update_state_callback,
            get_state_callback,
            workflow_id,
            schedule_minutes,
        )

        return {
            "success": True,
            "workflow_id": workflow_id,
            "num_images": len(prompts),
            "final_output_path": output_paths[0] if output_paths else None,
            "output_paths": output_paths,
            "message": f"Multi-image text-to-image workflow completed successfully ({len(prompts)} images)",
        }

    except Exception as e:
        update_state_on_error(update_state_callback, workflow_id, e)
        raise e
