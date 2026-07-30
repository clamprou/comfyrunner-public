"""
JSON file I/O utilities.
"""

import os
import json
from typing import Any


def read_json(path: str, default: Any) -> Any:
    """
    Read JSON file and return data, or default if file doesn't exist or is invalid.
    
    Args:
        path: Path to the JSON file.
        default: Default value to return if file doesn't exist or is invalid.
        
    Returns:
        The parsed JSON data or the default value.
    """
    if not os.path.exists(path):
        return default
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def write_json(path: str, data: Any) -> None:
    """
    Write data to JSON file with indentation.
    
    Args:
        path: Path to the JSON file.
        data: Data to write to the file.
    """
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
