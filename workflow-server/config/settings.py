"""
Configuration settings and constants for the workflow server.

Writable storage:
- Prefer WORKFLOW_DATA_DIR when provided by Electron.
- Otherwise default to OS user-data locations (never repo-local `workflow-server/data`).
"""

import os
import sys
from typing import Optional


# ==============================================================================
# ENVIRONMENT LOADING
# ==============================================================================

def load_env_file(filepath: str) -> None:
    """
    Load environment variables from a .env file.
    Only sets variables that are not already in the environment.
    """
    if not os.path.exists(filepath):
        return
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key not in os.environ:
                    os.environ[key] = value


def _project_root() -> str:
    """Project root (repo root). When frozen, use executable dir or env."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _server_dir() -> str:
    """
    Directory that contains workflows/ and outputs/ beneath it.

    Frozen: WORKFLOW_DATA_DIR if set, else <exe>/data.
    Non-frozen: WORKFLOW_DATA_DIR if set (Electron), else OS user-data fallback.
    """
    def _default_user_data_dir() -> str:
        app_name = "ComfyRunner"
        if sys.platform.startswith("win"):
            appdata = os.environ.get("APPDATA")
            if appdata:
                return os.path.join(appdata, app_name, "workflow-server-data")
            home = os.path.expanduser("~")
            return os.path.join(home, "AppData", "Roaming", app_name, "workflow-server-data")
        if sys.platform == "darwin":
            home = os.path.expanduser("~")
            return os.path.join(home, "Library", "Application Support", app_name, "workflow-server-data")
        # linux and other unix-like
        xdg = os.environ.get("XDG_CONFIG_HOME")
        if xdg:
            return os.path.join(xdg, app_name, "workflow-server-data")
        home = os.path.expanduser("~")
        return os.path.join(home, ".config", app_name, "workflow-server-data")

    if getattr(sys, 'frozen', False):
        base = os.environ.get('WORKFLOW_DATA_DIR')
        if base:
            return base
        return os.path.join(os.path.dirname(sys.executable), 'data')
    env_data = os.environ.get('WORKFLOW_DATA_DIR')
    if env_data:
        return env_data
    return _default_user_data_dir()


_project_root_val = _project_root()
_env_local = os.path.join(_project_root_val, '.env.local')
_env_file = os.path.join(_project_root_val, '.env')
if os.path.exists(_env_local):
    load_env_file(_env_local)
elif os.path.exists(_env_file):
    load_env_file(_env_file)


# ==============================================================================
# DIRECTORY PATHS
# ==============================================================================

_server_dir_val = _server_dir()
# _server_dir_val is always a writable root now; no repo-local fallback.
DATA_DIR = _server_dir_val
WORKFLOWS_DIR = os.path.join(_server_dir_val, 'workflows')
OUTPUTS_DIR = os.path.join(_server_dir_val, 'outputs')
STORED_WORKFLOWS_DIR = os.path.join(DATA_DIR, 'stored_workflows')
STORED_WORKFLOWS_USERS_DIR = os.path.join(STORED_WORKFLOWS_DIR, 'users')


# ==============================================================================
# FILE PATHS
# ==============================================================================

PREFERENCES_PATH = os.path.join(DATA_DIR, 'preferences.json')
HISTORY_PATH = os.path.join(DATA_DIR, 'history.json')
PROMPT_HISTORY_PATH = os.path.join(DATA_DIR, 'prompt_history.json')

# ==============================================================================
# SQLITE STORAGE (see docs/workflow-server/STORAGE_IMPROVEMENT_PLAN.md)
# ==============================================================================

WORKFLOW_DB_PATH = os.getenv('WORKFLOW_DB_PATH', os.path.join(DATA_DIR, 'workflow_server.db'))
USE_SQLITE_STORAGE = os.getenv('USE_SQLITE_STORAGE', 'true').lower() in ('1', 'true', 'yes')
WORKFLOW_FILES_DIR = STORED_WORKFLOWS_USERS_DIR

# Hard cap on stored execution-history rows per (workflow_id, user_id): newest survives, oldest deleted.
WORKFLOW_PROMPT_HISTORY_STORAGE_MAX = 50


# ==============================================================================
# API CONFIGURATION
# ==============================================================================

AI_API_BASE_URL = os.getenv('AI_API_BASE_URL') or os.getenv('VITE_API_BASE_URL') or 'http://localhost:8001'
AI_API_INTERNAL_TOKEN = os.getenv('AI_API_INTERNAL_TOKEN', '')


def is_local_api_server(api_base_url: Optional[str] = None) -> bool:
    """True when workflow-server talks to an api-server bound on this machine."""
    u = ((api_base_url if api_base_url is not None else AI_API_BASE_URL) or '').lower()
    return 'localhost' in u or '127.0.0.1' in u or u.startswith('http://127.0.0.1')


def internal_service_auth_headers() -> Optional[dict]:
    tok = (AI_API_INTERNAL_TOKEN or '').strip()
    return {'X-Internal-Service-Token': tok} if tok else None


# Default ComfyUI server URL
DEFAULT_COMFYUI_URL = os.getenv('COMFYUI_URL', 'http://127.0.0.1:8188')

# Max wall-clock time to wait while polling for ComfyUI workflow completion (24 hours).
WORKFLOW_COMPLETION_TIMEOUT_SECONDS = 86400


def effective_workflow_completion_timeout(explicit: Optional[int] = None) -> int:
    """
    Seconds to wait for ComfyUI to finish.

    Resolution order: optional env WORKFLOW_COMPLETION_TIMEOUT_SECONDS, then explicit
    argument (e.g. from a caller), else WORKFLOW_COMPLETION_TIMEOUT_SECONDS.

    The final value is clamped to at least WORKFLOW_COMPLETION_TIMEOUT_SECONDS so stale
    PyInstaller defaults (historically 300/600s) or a mis-set env cannot shorten the wait.
    Longer values (e.g. multi-day) are still allowed when set via env or explicit.
    """
    floor = WORKFLOW_COMPLETION_TIMEOUT_SECONDS
    candidate: Optional[int] = None
    raw = os.environ.get("WORKFLOW_COMPLETION_TIMEOUT_SECONDS")
    if raw is not None and str(raw).strip() != "":
        try:
            candidate = max(1, int(raw))
        except ValueError:
            pass
    if candidate is None and explicit is not None:
        candidate = explicit
    if candidate is None:
        candidate = floor
    return max(floor, candidate)


# ==============================================================================
# ENSURE DIRECTORIES EXIST
# ==============================================================================

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(WORKFLOWS_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)
os.makedirs(STORED_WORKFLOWS_DIR, exist_ok=True)
os.makedirs(STORED_WORKFLOWS_USERS_DIR, exist_ok=True)
