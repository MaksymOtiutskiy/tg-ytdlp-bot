"""
Memory of the AI buddy that survives restarts (MongoDB through state_store; RAM only without it).

Per chat one document in the "ai_memory" collection:
  history    the latest messages (what the model sees as the transcript)
  summary    a short rolling summary of everything older: topics, running jokes, plans, what was asked
             of the persona. Written by the model after a conversation calms down (see ai_buddy).
  pending    messages since the last summary
  last_at    time of the latest message
  nicknames  names the chat calls the persona besides AI_PERSONA_NAME (learned while summarising)

Private chats are kept apart from groups: a chat's memory is only ever shown in that chat (and a
group's memory to members of that group in their private chat with the bot).
"""

import threading
import time

from HELPERS.logger import logger

_COLLECTION = "ai_memory"
_cache = {}      # chat_id -> dict
_dirty = set()
_lock = threading.RLock()
_loop_started = False
_on_idle = None  # callback(chat_id) when a chat calmed down with unsummarised messages


def _collection():
    from HELPERS import state_store
    if not state_store.enabled():
        return None
    try:
        return state_store._db()[_COLLECTION]
    except Exception as e:
        logger.warning(f"[MEMORY] MongoDB unavailable: {e}")
        return None


def _empty():
    return {"history": [], "summary": "", "pending": 0, "last_at": 0.0, "nicknames": [], "title": "", "rules": []}


def get(chat_id) -> dict:
    """The chat's memory (loaded once, then kept in RAM). Mutate it only through the functions below."""
    chat_id = int(chat_id)
    with _lock:
        doc = _cache.get(chat_id)
        if doc is not None:
            return doc
    doc = _empty()
    coll = _collection()
    if coll is not None:
        try:
            stored = coll.find_one({"_id": chat_id}) or {}
            for key in doc:
                if key in stored:
                    doc[key] = stored[key]
        except Exception as e:
            logger.warning(f"[MEMORY] load {chat_id} failed: {e}")
    with _lock:
        return _cache.setdefault(chat_id, doc)


def touch(chat_id, history):
    """A new message: keep the history, count it for the next summary."""
    doc = get(chat_id)
    with _lock:
        doc["history"] = list(history)
        doc["pending"] = int(doc.get("pending", 0)) + 1
        doc["last_at"] = time.time()
        _dirty.add(int(chat_id))
    _start_loop()


def save_history(chat_id, history):
    doc = get(chat_id)
    with _lock:
        doc["history"] = list(history)
        _dirty.add(int(chat_id))


def set_summary(chat_id, summary, nicknames=None):
    doc = get(chat_id)
    with _lock:
        doc["summary"] = (summary or "").strip()[:2000]
        doc["pending"] = 0
        if nicknames:
            known = [n for n in doc.get("nicknames", []) if n]
            for name in nicknames:
                if name and name.lower() not in {k.lower() for k in known}:
                    known.append(name)
            doc["nicknames"] = known[-8:]
        _dirty.add(int(chat_id))
    flush()


def set_field(chat_id, key, value):
    """Title of the chat, the admin's standing rules and the like."""
    doc = get(chat_id)
    with _lock:
        if doc.get(key) == value:
            return
        doc[key] = value
        _dirty.add(int(chat_id))
    _start_loop()


def forget(chat_id):
    """Drop everything remembered about a chat (summary, history, nicknames)."""
    chat_id = int(chat_id)
    with _lock:
        _cache[chat_id] = _empty()
        _dirty.discard(chat_id)
    coll = _collection()
    if coll is not None:
        try:
            coll.delete_one({"_id": chat_id})
        except Exception as e:
            logger.warning(f"[MEMORY] forget {chat_id} failed: {e}")


def flush():
    coll = _collection()
    with _lock:
        chats = list(_dirty)
        _dirty.clear()
        docs = {c: dict(_cache.get(c) or {}) for c in chats}
    if coll is None:
        return
    for chat_id, doc in docs.items():
        try:
            coll.replace_one({"_id": chat_id}, {"_id": chat_id, **doc}, upsert=True)
        except Exception as e:
            logger.warning(f"[MEMORY] save {chat_id} failed: {e}")
            with _lock:
                _dirty.add(chat_id)


def on_idle(callback):
    global _on_idle
    _on_idle = callback


def _idle_chats(idle_seconds, minimum):
    now = time.time()
    with _lock:
        return [c for c, d in _cache.items()
                if d.get("pending", 0) >= minimum and now - float(d.get("last_at") or 0) >= idle_seconds]


def _loop():
    from CONFIG.config import Config
    while True:
        time.sleep(15)
        try:
            flush()
            idle = float(getattr(Config, "AI_SUMMARY_IDLE_MINUTES", 20) or 20) * 60
            minimum = int(getattr(Config, "AI_SUMMARY_MIN_MESSAGES", 6) or 6)
            if _on_idle is not None:
                for chat_id in _idle_chats(idle, minimum):
                    with _lock:
                        _cache[chat_id]["last_at"] = time.time()  # not again until something new comes
                    _on_idle(chat_id)
        except Exception as e:
            logger.warning(f"[MEMORY] loop: {e}")


def _start_loop():
    global _loop_started
    with _lock:
        if _loop_started:
            return
        _loop_started = True
    threading.Thread(target=_loop, daemon=True, name="ai-memory").start()
