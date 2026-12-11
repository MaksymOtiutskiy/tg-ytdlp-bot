"""
Settings the owner gives the bot in Telegram (the /setup wizard), kept on top of the configuration.

They live in MongoDB (DATABASE_URL, so a host with an ephemeral disk keeps them) and in the git-ignored
users/bot_settings.json (read first, so loading needs no network). A value set here wins over the
template and the environment; /setup can clear it again.

Each value is put on Config and in os.environ, because some modules read one and some the other.
Lists (ADMIN, ALLOWED_GROUP) are merged with what the configuration already has.

Loaded from CONFIG/config_env.py right after the environment, before any other module looks at Config.
This module must not import Config at the top (it is loaded while Config is being built).
"""

import json
import os
import threading

_FILE = os.path.join("users", "bot_settings.json")
_KV_KEY = "bot_settings"
_MERGED = ("ADMIN", "ALLOWED_GROUP")   # lists: stored ids are added to the configured ones
_SECRET_WORDS = ("KEY", "TOKEN", "PASSWORD", "SECRET")
_lock = threading.RLock()
_data = None
_base = {}  # Config values before the stored ones were applied (for clearing a setting)


def is_secret(key: str) -> bool:
    return any(word in key.upper() for word in _SECRET_WORDS)


def mask(key: str, value) -> str:
    """What may be shown for a value: secrets as "gsk_…a1b2"."""
    if value in (None, ""):
        return "—"
    text = str(value)
    if is_secret(key):
        return f"{text[:4]}…{text[-4:]}" if len(text) > 12 else "••••"
    if isinstance(value, list):
        return ", ".join(str(x) for x in value) or "—"
    return text if len(text) <= 60 else text[:57] + "…"


def _read_file():
    try:
        with open(_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _write_file(data):
    try:
        os.makedirs(os.path.dirname(_FILE), exist_ok=True)
        tmp = _FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _FILE)
    except OSError:
        pass


def _load():
    global _data
    with _lock:
        if _data is not None:
            return _data
        data = _read_file()
        if data is None:
            from HELPERS import state_store
            data = state_store.kv_get(_KV_KEY, {}) if state_store.enabled() else {}
            data = data if isinstance(data, dict) else {}
            if data:
                _write_file(data)
        _data = data
        return _data


def reload_from_db():
    """After a failover takeover: the database copy is the fresh one."""
    global _data
    from HELPERS import state_store
    if not state_store.enabled():
        return
    stored = state_store.kv_get(_KV_KEY, None)
    if isinstance(stored, dict):
        with _lock:
            _data = stored
            _write_file(stored)
        apply()


def all_values() -> dict:
    with _lock:
        return dict(_load())


def get(key, default=None):
    with _lock:
        return _load().get(key, default)


def _save():
    with _lock:
        data = dict(_load())
    _write_file(data)
    from HELPERS import state_store
    if state_store.enabled():
        threading.Thread(target=state_store.kv_set, args=(_KV_KEY, data), daemon=True).start()


def _config():
    from CONFIG._config import Config  # the same class object config_env fills in
    return Config


def _put(key, value):
    Config = _config()
    if key not in _base:
        _base[key] = getattr(Config, key, None)
    if key in _MERGED:
        current = list(_base.get(key) or [])
        # the template's placeholder ids are not people or groups
        current = [x for x in current if x not in PLACEHOLDER_ADMINS + PLACEHOLDER_GROUPS]
        merged = list(value or []) + [x for x in current if x not in (value or [])]
        existing = getattr(Config, key, None)
        if isinstance(existing, list):
            existing[:] = merged  # modules that hold the list object see the change too
        else:
            setattr(Config, key, merged)
        return
    setattr(Config, key, value)
    if value in (None, ""):
        os.environ.pop(key, None)
    elif not isinstance(value, (list, dict)):
        os.environ[key] = str(value)


def apply():
    """Put every stored value on Config / os.environ (startup, takeover)."""
    for key, value in all_values().items():
        try:
            _put(key, value)
        except Exception:
            pass


def set(key, value):
    """Store one value and use it right away."""
    with _lock:
        _load()[key] = value
    _save()
    _put(key, value)
    _refresh(key)


def unset(key):
    with _lock:
        had = key in _load()
        _load().pop(key, None)
    if not had:
        return
    _save()
    base = _base.get(key)
    Config = _config()
    if key in _MERGED:
        existing = getattr(Config, key, None)
        if isinstance(existing, list):
            existing[:] = list(base or [])
    else:
        setattr(Config, key, base)
        if base in (None, "") or isinstance(base, (list, dict)):
            os.environ.pop(key, None)
        else:
            os.environ[key] = str(base)  # back to the configured value
    _refresh(key)


def clear_all():
    for key in list(all_values()):
        unset(key)


def add_to_list(key, item):
    values = list(get(key) or [])
    if item not in values:
        values.append(item)
        set(key, values)


def remove_from_list(key, item):
    values = [x for x in (get(key) or []) if x != item]
    set(key, values)


PLACEHOLDER_ADMINS = (0, 111111111111)
PLACEHOLDER_GROUPS = (-100111111111111, -1002222222222222)


def owners() -> list:
    """Real admin ids (the template's placeholders do not count)."""
    return [x for x in (getattr(_config(), "ADMIN", None) or []) if x not in PLACEHOLDER_ADMINS]


def _refresh(key):
    """Drop what was built from the old value, so the new one is used at once."""
    try:
        if key.startswith("AI_") or key in ("NVIDIA_API_KEY", "GEMINI_API_KEY"):
            from HELPERS import ai_client
            for name in ("_openai", "_anthropic", "_deep_client", "_vision_client"):
                cached = getattr(ai_client, name, None)
                if hasattr(cached, "cache_clear"):
                    cached.cache_clear()
        if key.startswith("AI_PERSONA") or key.startswith("GOOGLE_SERVICE"):
            from HELPERS import persona_store
            persona_store._session.cache_clear()
            persona_store._invalidate()
        if key == "DEFAULT_LANGUAGE":
            from CONFIG.LANGUAGES.language_router import language_router
            language_router.default_language = None
    except Exception:
        pass
