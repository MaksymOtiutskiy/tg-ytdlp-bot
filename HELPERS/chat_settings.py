"""
Per-chat settings changed from the /menu (or by asking the AI buddy), kept in MongoDB when
DATABASE_URL is set, otherwise in RAM. Defaults come from Config, so environment variables are
only needed for secrets and identity; everything else is set in the bot.

Keys:
  links            download links in this group (False: only chat, e.g. another bot downloads)
  skip_sites       domains not downloaded here ("instagram.com", ...)
  quality          "480" | "720" | "1080" | "best" for automatic group downloads
  compact_caption  short video captions in groups
  ai               the AI buddy talks in this chat
  chattiness       "quiet" | "normal" | "chatty"
  memes            reactions, stickers, GIFs and memes on its own
"""

import threading

from CONFIG.config import Config
from HELPERS.logger import logger

_cache = {}
_lock = threading.RLock()

CHATTINESS = {
    #           conversation cooldown s, react/meme chance, video comment chance, conversation minutes
    "quiet":   {"cooldown": 300, "react": 0.08, "comment": 0.1, "minutes": 3},
    "normal":  {"cooldown": 90,  "react": 0.25, "comment": 0.3, "minutes": 5},
    "chatty":  {"cooldown": 30,  "react": 0.4,  "comment": 0.5, "minutes": 8},
}
QUALITIES = ("480", "720", "1080", "best")


def _defaults():
    return {
        "links": True,
        "skip_sites": [],
        "quality": "720",
        "compact_caption": bool(getattr(Config, "GROUP_COMPACT_CAPTION", True)),
        "ai": bool(getattr(Config, "AI_ENABLED", True)),
        "chattiness": "normal",
        "memes": True,
    }


def _load(chat_id):
    with _lock:
        if chat_id in _cache:
            return _cache[chat_id]
    data = {}
    try:
        from HELPERS import state_store
        data = state_store.kv_get(f"chat:{chat_id}", {}) or {}
        if "links" not in data and state_store.kv_get(f"links_off:{chat_id}", False):
            data["links"] = False  # older /links off
    except Exception as e:
        logger.debug(f"[SETTINGS] load {chat_id} failed: {e}")
    with _lock:
        _cache[chat_id] = dict(data)
        return _cache[chat_id]


def get(chat_id, key):
    value = _load(chat_id).get(key)
    return _defaults().get(key) if value is None else value


def all_settings(chat_id):
    merged = _defaults()
    merged.update({k: v for k, v in _load(chat_id).items() if v is not None})
    return merged


def set(chat_id, key, value):
    data = _load(chat_id)
    with _lock:
        data[key] = value
        snapshot = dict(data)
    logger.info(f"[SETTINGS] {chat_id} {key} = {value}")
    try:
        from HELPERS import state_store
        if state_store.enabled():
            threading.Thread(target=state_store.kv_set, args=(f"chat:{chat_id}", snapshot), daemon=True).start()
    except Exception as e:
        logger.debug(f"[SETTINGS] save {chat_id} failed: {e}")
    return value


def chattiness(chat_id):
    return CHATTINESS.get(get(chat_id, "chattiness"), CHATTINESS["normal"])


# --- sites ----------------------------------------------------------------------

def normalize_site(value: str) -> str:
    import re
    value = (value or "").strip().lower()
    value = re.sub(r"^https?://", "", value).split("/")[0].split("?")[0]
    if value.startswith("www."):
        value = value[4:]
    aliases = {"інста": "instagram.com", "инста": "instagram.com", "instagram": "instagram.com", "insta": "instagram.com",
               "тікток": "tiktok.com", "тикток": "tiktok.com", "tiktok": "tiktok.com", "ютуб": "youtube.com",
               "youtube": "youtube.com", "youtu.be": "youtube.com", "твіттер": "x.com", "twitter": "x.com",
               "twitter.com": "x.com", "x": "x.com", "фейсбук": "facebook.com", "facebook": "facebook.com",
               "fb.watch": "facebook.com", "reddit": "reddit.com", "pinterest": "pinterest.com", "pin.it": "pinterest.com"}
    value = aliases.get(value, value)
    if value and "." not in value:
        value += ".com"
    return value


def skip_site(chat_id, site):
    site = normalize_site(site)
    if not site:
        return None
    sites = [s for s in get(chat_id, "skip_sites") if s != site] + [site]
    set(chat_id, "skip_sites", sites)
    return site


def allow_site(chat_id, site):
    site = normalize_site(site)
    sites = [s for s in get(chat_id, "skip_sites") if s != site]
    set(chat_id, "skip_sites", sites)
    return site


def site_skipped(chat_id, url) -> bool:
    sites = get(chat_id, "skip_sites") or []
    if not sites:
        return False
    host = normalize_site(url)
    return any(host == s or host.endswith("." + s) for s in sites)
