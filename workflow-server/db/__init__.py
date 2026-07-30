"""
SQLite storage for workflow-server (workflows, state, preferences, history).
"""

from db.connection import get_connection, init_db, ensure_db_initialized
from db.schema import SCHEMA_SQL

__all__ = [
    "get_connection",
    "init_db",
    "ensure_db_initialized",
    "SCHEMA_SQL",
]
