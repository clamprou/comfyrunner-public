"""
Configuration module for the workflow server.
"""

from config.settings import (
    DATA_DIR,
    WORKFLOWS_DIR,
    OUTPUTS_DIR,
    STORED_WORKFLOWS_DIR,
    STORED_WORKFLOWS_USERS_DIR,
    PREFERENCES_PATH,
    HISTORY_PATH,
    PROMPT_HISTORY_PATH,
    AI_API_BASE_URL,
)
from config.logging_config import setup_logging, logger

__all__ = [
    'DATA_DIR',
    'WORKFLOWS_DIR',
    'OUTPUTS_DIR',
    'STORED_WORKFLOWS_DIR',
    'STORED_WORKFLOWS_USERS_DIR',
    'PREFERENCES_PATH',
    'HISTORY_PATH',
    'PROMPT_HISTORY_PATH',
    'AI_API_BASE_URL',
    'setup_logging',
    'logger',
]
