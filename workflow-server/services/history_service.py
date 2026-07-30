"""
History service - generation history.
Uses SQLite when USE_SQLITE_STORAGE, else JSON file.
"""

from config.settings import USE_SQLITE_STORAGE, HISTORY_PATH
from utils.json_utils import read_json, write_json

if USE_SQLITE_STORAGE:
    from db.repositories.history_repo import get_history_db, append_history_db


def append_history(item: dict) -> None:
    """Append an item to the generation history."""
    if USE_SQLITE_STORAGE:
        append_history_db(item, user_id=None)
        return
    history = read_json(HISTORY_PATH, [])
    history.insert(0, item)
    write_json(HISTORY_PATH, history)


def get_history() -> list:
    """Get generation history."""
    if USE_SQLITE_STORAGE:
        return get_history_db(user_id=None)
    return read_json(HISTORY_PATH, [])
