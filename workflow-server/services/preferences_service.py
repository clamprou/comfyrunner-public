"""

Preferences service - global preferences (ComfyUI path, etc.).

Uses SQLite when USE_SQLITE_STORAGE, else JSON file.

"""



from config.settings import USE_SQLITE_STORAGE, PREFERENCES_PATH

from utils.json_utils import read_json, write_json



if USE_SQLITE_STORAGE:

    from db.repositories.preferences_repo import get_preferences_db, set_preferences_db



GLOBAL_USER_ID = ""

DEFAULT_LLM_PROVIDER = "platform"
VALID_LLM_PROVIDERS = frozenset({"platform", "openai", "custom"})



def _load_preferences_raw() -> dict:

    """Load preferences without applying defaults."""

    if USE_SQLITE_STORAGE:

        return get_preferences_db(GLOBAL_USER_ID) or {}

    return read_json(PREFERENCES_PATH, {}) or {}




def _save_preferences_raw(preferences: dict) -> None:

    """Persist preferences as-is."""

    if USE_SQLITE_STORAGE:

        set_preferences_db(GLOBAL_USER_ID, preferences)

        return

    write_json(PREFERENCES_PATH, preferences)




def _normalize_llm_provider(preferences: dict) -> tuple[dict, bool]:

    """Ensure llmProvider exists and is valid. Returns (prefs, changed)."""

    prefs = dict(preferences or {})

    provider = str(prefs.get("llmProvider") or "").lower().strip()

    if provider not in VALID_LLM_PROVIDERS:

        prefs["llmProvider"] = DEFAULT_LLM_PROVIDER

        return prefs, True

    if prefs.get("llmProvider") != provider:

        prefs["llmProvider"] = provider

        return prefs, True

    return prefs, False




def ensure_default_preferences() -> dict:

    """Initialize missing defaults (e.g. first app launch) and persist them."""

    return get_preferences()




def get_preferences() -> dict:

    """Get global preferences, applying defaults for first-time users."""

    prefs, changed = _normalize_llm_provider(_load_preferences_raw())

    if changed:

        _save_preferences_raw(prefs)

    return prefs




def set_preferences(preferences: dict) -> None:

    """Save global preferences."""

    prefs, _ = _normalize_llm_provider(preferences)

    _save_preferences_raw(prefs)




def uses_platform_llm() -> bool:

    """

    True when prompt generation uses Platform AI (api-server credits).

    False when the user configured OpenAI or a custom/local LLM endpoint.

    """

    prefs = get_preferences()

    return prefs.get("llmProvider") == DEFAULT_LLM_PROVIDER


def get_youtube_auto_upload_privacy() -> str:

    """

    Visibility for workflow auto-uploads (YouTube privacyStatus): 'private' or 'public'.

    Stored in preferences as youtubeAutoUploadPrivacy; defaults to private.

    """

    raw = get_preferences().get("youtubeAutoUploadPrivacy")

    if raw is None:

        return "private"

    normalized = str(raw).strip().lower()

    return "public" if normalized == "public" else "private"


