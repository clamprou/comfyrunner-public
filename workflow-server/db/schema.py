"""
SQLite schema for workflow-server storage.
See docs/workflow-server/STORAGE_IMPROVEMENT_PLAN.md.
"""

SCHEMA_SQL = """
-- Lightweight user registry (id = external user id, e.g. from auth)
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Workflow metadata (replaces metadata.json)
CREATE TABLE IF NOT EXISTS workflows (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  name TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  filename TEXT NOT NULL,
  original_filename TEXT,
  file_size INTEGER,
  last_used TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id),
  UNIQUE (user_id, filename)
);

CREATE INDEX IF NOT EXISTS idx_workflows_user ON workflows(user_id);

-- Workflow execution state (replaces workflow_state_<user_id>.json).
-- workflow_id may refer to cached workflows (sync) not in workflows table.
CREATE TABLE IF NOT EXISTS workflow_states (
  workflow_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  is_active INTEGER NOT NULL DEFAULT 0,
  is_running INTEGER NOT NULL DEFAULT 0,
  last_execution_time TEXT,
  next_execution_time TEXT,
  last_prompt_id TEXT,
  execution_count INTEGER NOT NULL DEFAULT 0,
  execution_phase TEXT,
  execution_progress REAL,
  cancelled INTEGER NOT NULL DEFAULT 0,
  youtube_upload_status TEXT,
  youtube_upload_error TEXT,
  youtube_video_url TEXT,
  youtube_uploaded_at TEXT,
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (workflow_id),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_workflow_states_user ON workflow_states(user_id);

-- User preferences (Phase 3; use user_id = '' for global)
CREATE TABLE IF NOT EXISTS preferences (
  user_id TEXT NOT NULL PRIMARY KEY,
  preferences_json TEXT NOT NULL DEFAULT '{}',
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Generation history (Phase 3)
CREATE TABLE IF NOT EXISTS generation_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT,
  item_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_generation_history_user ON generation_history(user_id);

-- Prompt history per workflow (Phase 3). workflow_id may be cache-only (not in workflows).
CREATE TABLE IF NOT EXISTS prompt_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  workflow_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  concept TEXT,
  prompts_json TEXT NOT NULL,
  summary TEXT,
  embedding_json TEXT,
  workflow_kind TEXT,
  output_destination TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_prompt_history_workflow ON prompt_history(workflow_id);

-- Synced workflow list from frontend (Phase 4). Persisted per user, hydrated into in-memory cache.
CREATE TABLE IF NOT EXISTS workflow_sync (
  user_id TEXT NOT NULL PRIMARY KEY,
  data_json TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
"""
