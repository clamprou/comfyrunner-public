"""
Prompt history service - per-workflow prompt history.
Uses SQLite when USE_SQLITE_STORAGE, else JSON file.
"""

import json
import logging
from datetime import datetime
from typing import List, Optional, Tuple

from config.settings import USE_SQLITE_STORAGE, PROMPT_HISTORY_PATH, WORKFLOW_PROMPT_HISTORY_STORAGE_MAX
from utils.json_utils import read_json, write_json
from services.ai_service import generate_embedding, generate_prompt_summary, cosine_similarity

if USE_SQLITE_STORAGE:
    from db.repositories.workflow_repo import ensure_user_db
    from db.repositories.prompt_history_repo import (
        get_prompt_history_db,
        save_prompt_history_db,
        clear_prompt_history_db,
        count_prompt_history_db,
    )

logger = logging.getLogger(__name__)


def get_prompt_history(
    workflow_id: str,
    user_id: str = "",
    limit: Optional[int] = None,
    offset: int = 0,
) -> list:
    """Get prompt history for a workflow. Omit limit to return all rows (e.g. embedding search)."""
    if USE_SQLITE_STORAGE:
        return get_prompt_history_db(workflow_id, user_id, limit=limit, offset=offset)
    history = read_json(PROMPT_HISTORY_PATH, {})
    entries = history.get(workflow_id, [])
    if limit is None:
        return list(entries)
    return list(entries[offset : offset + limit])


def get_prompt_history_total_count(workflow_id: str, user_id: str = "") -> int:
    """Total entries for workflow (ignores limit/offset)."""
    if USE_SQLITE_STORAGE:
        return count_prompt_history_db(workflow_id, user_id)
    history = read_json(PROMPT_HISTORY_PATH, {})
    return len(history.get(workflow_id, []))


def save_prompt_history(
    workflow_id: str,
    prompts: list,
    concept: str,
    user_id: str = "",
    workflow_kind: Optional[str] = None,
    output_destination: Optional[str] = None,
) -> None:
    """Save new prompts to history for a workflow."""
    if USE_SQLITE_STORAGE:
        ensure_user_db(user_id)
        summary = generate_prompt_summary(prompts, concept, user_id=user_id or None)
        embedding = None
        if summary:
            embedding_text = f"{concept}\n\n{summary}"
            embedding = generate_embedding(embedding_text, user_id=user_id or None)
        save_prompt_history_db(
            workflow_id,
            user_id,
            prompts,
            concept,
            summary=summary,
            embedding=embedding,
            workflow_kind=workflow_kind,
            output_destination=output_destination,
        )
        return
    history = read_json(PROMPT_HISTORY_PATH, {})
    if workflow_id not in history:
        history[workflow_id] = []
    summary = generate_prompt_summary(prompts, concept, user_id=user_id or None)
    embedding = None
    if summary:
        embedding_text = f"{concept}\n\n{summary}"
        embedding = generate_embedding(embedding_text, user_id=user_id or None)
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "concept": concept,
        "prompts": prompts,
    }
    if workflow_kind:
        entry["workflow_kind"] = workflow_kind
    if output_destination:
        entry["output_destination"] = output_destination
    if summary:
        entry["summary"] = summary
    if embedding:
        entry["embedding"] = embedding
    history[workflow_id].insert(0, entry)
    if len(history[workflow_id]) > WORKFLOW_PROMPT_HISTORY_STORAGE_MAX:
        history[workflow_id] = history[workflow_id][:WORKFLOW_PROMPT_HISTORY_STORAGE_MAX]
    write_json(PROMPT_HISTORY_PATH, history)


def get_relevant_prompts(
    workflow_id: str, concept: str, limit: int = 5, user_id: str = ""
) -> Tuple[List[str], List[str]]:
    """Get relevant prompts using embeddings-based similarity search."""
    history = get_prompt_history(workflow_id, user_id)
    if not history:
        return ([], [])
    concept_embedding = generate_embedding(concept, user_id=user_id or None)
    if not concept_embedding:
        logger.warning("Failed to generate concept embedding, falling back to recent prompts")
        all_prompts = []
        summaries = []
        for entry in history[:limit]:
            if isinstance(entry, dict) and "prompts" in entry:
                all_prompts.extend(entry["prompts"])
                if "summary" in entry:
                    summaries.append(entry["summary"])
        return (all_prompts, summaries)
    entries_with_similarity = []
    for entry in history:
        if isinstance(entry, dict) and "prompts" in entry and "embedding" in entry:
            try:
                similarity = cosine_similarity(concept_embedding, entry["embedding"])
                entries_with_similarity.append((similarity, entry))
            except Exception as e:
                logger.warning(f"Failed to calculate similarity for entry: {str(e)}")
                entries_with_similarity.append((0.0, entry))
        elif isinstance(entry, dict) and "prompts" in entry:
            entries_with_similarity.append((0.0, entry))
    entries_with_similarity.sort(key=lambda x: x[0], reverse=True)
    all_prompts = []
    summaries = []
    for _sim, entry in entries_with_similarity[:limit]:
        if "prompts" in entry:
            all_prompts.extend(entry["prompts"])
        if "summary" in entry:
            summaries.append(entry["summary"])
    return (all_prompts, summaries)


def get_recent_prompts(workflow_id: str, limit: int = 20, user_id: str = "") -> list:
    """Get recent prompts (flattened). DEPRECATED: use get_relevant_prompts."""
    history = get_prompt_history(workflow_id, user_id)
    all_prompts = []
    for entry in history[:limit]:
        if isinstance(entry, dict) and "prompts" in entry:
            all_prompts.extend(entry["prompts"])
    return all_prompts


def clear_prompt_history(workflow_id: str, user_id: str = "") -> None:
    """Clear prompt history for a workflow."""
    if USE_SQLITE_STORAGE:
        clear_prompt_history_db(workflow_id, user_id)
        return
    history = read_json(PROMPT_HISTORY_PATH, {})
    if workflow_id in history:
        del history[workflow_id]
        write_json(PROMPT_HISTORY_PATH, history)
