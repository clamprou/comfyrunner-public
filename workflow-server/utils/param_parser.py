"""
Parameter parsing utilities.
"""

from typing import Optional


def parse_int_param(value: str) -> Optional[int]:
    """
    Parse a string to int, returning None if invalid.
    
    Args:
        value: String value to parse.
        
    Returns:
        The parsed integer or None if parsing fails.
    """
    try:
        if value and value.strip():
            return int(value)
    except ValueError:
        pass
    return None


def parse_float_param(value: str) -> Optional[float]:
    """
    Parse a string to float, returning None if invalid.
    
    Args:
        value: String value to parse.
        
    Returns:
        The parsed float or None if parsing fails.
    """
    try:
        if value and value.strip():
            return float(value)
    except ValueError:
        pass
    return None
