"""
Migrate existing JSON storage (workflow_state_*, metadata.json, workflow files)
into SQLite. Idempotent: skips users/workflows already present.
Run once when enabling USE_SQLITE_STORAGE. See docs/workflow-server/STORAGE_IMPROVEMENT_PLAN.md.
"""

from __future__ import annotations

import json
import logging
import os

from config.settings import (
    DATA_DIR,
    STORED_WORKFLOWS_USERS_DIR,
    USE_SQLITE_STORAGE,
    PREFERENCES_PATH,
    HISTORY_PATH,
    PROMPT_HISTORY_PATH,
)
from db.connection import init_db
from db.repositories.workflow_repo import ensure_user_db, get_workflow_by_id_db, insert_workflow_db
from db.repositories.workflow_state_repo import get_workflow_state_db, update_workflow_state_db
from db.repositories.preferences_repo import set_preferences_db
from db.repositories.history_repo import append_history_db
from utils.json_utils import read_json

logger = logging.getLogger(__name__)


def migrate() -> dict:
    """
    Migrate workflow_state_*.json and stored_workflows (metadata + files) into SQLite.
    Returns {"users": N, "workflows": M, "states": K, "errors": [...]}.
    """
    if not USE_SQLITE_STORAGE:
        return {"users": 0, "workflows": 0, "states": 0, "errors": ["USE_SQLITE_STORAGE is false"]}

    init_db()
    errors = []
    users_seen = set()
    workflows_created = 0
    states_created = 0

    # 1. Migrate workflow_state_<user_id>.json -> workflow_states
    if os.path.exists(DATA_DIR):
        for fn in os.listdir(DATA_DIR):
            if not fn.startswith("workflow_state_") or not fn.endswith(".json"):
                continue
            user_id = fn[len("workflow_state_"): -len(".json")]
            path = os.path.join(DATA_DIR, fn)
            try:
                data = read_json(path, {})
                ensure_user_db(user_id)
                users_seen.add(user_id)
                for wf_id, state in data.items():
                    if not isinstance(state, dict):
                        continue
                    existing = get_workflow_state_db(user_id, wf_id)
                    updates = {}
                    for k, v in state.items():
                        if k in (
                            "isActive",
                            "isRunning",
                            "lastExecutionTime",
                            "nextExecutionTime",
                            "lastPromptId",
                            "executionCount",
                            "executionPhase",
                            "executionProgress",
                            "cancelled",
                        ):
                            updates[k] = v
                    if updates:
                        update_workflow_state_db(user_id, wf_id, updates)
                        states_created += 1
            except Exception as e:
                errors.append(f"workflow_state {fn}: {e}")
                logger.exception("Migrate workflow_state %s", fn)

    # 2. Migrate stored_workflows metadata + files
    if os.path.exists(STORED_WORKFLOWS_USERS_DIR):
        for user_id in os.listdir(STORED_WORKFLOWS_USERS_DIR):
            user_dir = os.path.join(STORED_WORKFLOWS_USERS_DIR, user_id)
            if not os.path.isdir(user_dir):
                continue
            meta_path = os.path.join(user_dir, "metadata.json")
            if not os.path.exists(meta_path):
                continue
            try:
                meta = read_json(meta_path, {"workflows": []})
                ensure_user_db(user_id)
                users_seen.add(user_id)
                for w in meta.get("workflows", []):
                    if not isinstance(w, dict) or w.get("userId") != user_id:
                        continue
                    wf_id = w.get("id")
                    if not wf_id:
                        continue
                    if get_workflow_by_id_db(user_id, wf_id):
                        continue
                    filename = f"{wf_id}.json"
                    file_path = os.path.join(user_dir, filename)
                    if not os.path.exists(file_path):
                        errors.append(f"workflow file missing: users/{user_id}/{filename}")
                        continue
                    try:
                        insert_workflow_db(
                            workflow_id=wf_id,
                            user_id=user_id,
                            name=w.get("name") or "Unnamed",
                            description=w.get("description") or "",
                            filename=filename,
                            original_filename=w.get("filename"),
                            file_size=os.path.getsize(file_path),
                        )
                        workflows_created += 1
                    except Exception as e:
                        errors.append(f"workflow {user_id}/{wf_id}: {e}")
            except Exception as e:
                errors.append(f"metadata users/{user_id}: {e}")
                logger.exception("Migrate metadata users/%s", user_id)

    # 3. Migrate preferences, history, prompt_history (Phase 3)
    prefs_migrated = False
    history_migrated = 0
    prompt_history_migrated = 0
    try:
        if os.path.exists(PREFERENCES_PATH):
            prefs = read_json(PREFERENCES_PATH, {})
            if prefs:
                set_preferences_db("", prefs)
                prefs_migrated = True
        hist = read_json(HISTORY_PATH, [])
        if isinstance(hist, list):
            for item in hist:
                if isinstance(item, dict):
                    append_history_db(item, user_id=None)
                    history_migrated += 1
        ph = read_json(PROMPT_HISTORY_PATH, {})
        if isinstance(ph, dict):
            from db.connection import get_connection
            conn = get_connection()
            try:
                conn.execute("PRAGMA foreign_keys = OFF")
                conn.commit()
                for wf_id, entries in ph.items():
                    if not isinstance(entries, list):
                        continue
                    for entry in entries:
                        if not isinstance(entry, dict) or "prompts" not in entry:
                            continue
                        prompts = entry.get("prompts", [])
                        concept = entry.get("concept", "") or ""
                        summary = entry.get("summary")
                        emb = entry.get("embedding") if isinstance(entry.get("embedding"), list) else None
                        try:
                            conn.execute(
                                """
                                INSERT INTO prompt_history (workflow_id, user_id, concept, prompts_json, summary, embedding_json, created_at)
                                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                                """,
                                (wf_id, "", concept, json.dumps(prompts), summary, json.dumps(emb) if emb else None),
                            )
                            prompt_history_migrated += 1
                        except Exception as e:
                            errors.append(f"prompt_history {wf_id}: {e}")
                conn.commit()
            finally:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.commit()
                conn.close()
    except Exception as e:
        errors.append(f"Phase 3 migrate: {e}")
        logger.exception("Phase 3 migration")

    return {
        "users": len(users_seen),
        "workflows": workflows_created,
        "states": states_created,
        "preferences": prefs_migrated,
        "history": history_migrated,
        "prompt_history": prompt_history_migrated,
        "errors": errors,
    }


def cleanup_deprecated_json() -> list[str]:
    """
    Remove deprecated JSON files after migration (Phase 5).
    Keeps workflow JSON files (users/<user_id>/*.json). Returns list of removed paths.
    """
    if not USE_SQLITE_STORAGE:
        return []
    removed = []
    if os.path.exists(DATA_DIR):
        for fn in os.listdir(DATA_DIR):
            if fn.startswith("workflow_state_") and fn.endswith(".json"):
                p = os.path.join(DATA_DIR, fn)
                try:
                    os.remove(p)
                    removed.append(p)
                except OSError as e:
                    logger.warning("Cleanup remove %s: %s", p, e)
        for name in ("preferences.json", "history.json", "prompt_history.json"):
            p = os.path.join(DATA_DIR, name)
            if os.path.exists(p):
                try:
                    os.remove(p)
                    removed.append(p)
                except OSError as err:
                    logger.warning("Cleanup remove %s: %s", p, err)
    if os.path.exists(STORED_WORKFLOWS_USERS_DIR):
        for user_id in os.listdir(STORED_WORKFLOWS_USERS_DIR):
            meta = os.path.join(STORED_WORKFLOWS_USERS_DIR, user_id, "metadata.json")
            if os.path.exists(meta):
                try:
                    os.remove(meta)
                    removed.append(meta)
                except OSError as err:
                    logger.warning("Cleanup remove %s: %s", meta, err)
    return removed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = migrate()
    cleanup = os.getenv("REMOVE_LEGACY_JSON", "0").lower() in ("1", "true", "yes")
    if cleanup and not result.get("errors"):
        removed = cleanup_deprecated_json()
        result["removed"] = removed
    print(json.dumps(result, indent=2))
