"""
Memory of the AI buddy that survives restarts (MongoDB through state_store; RAM only without it).

Per chat one document in the "ai_memory" collection:
  history    the latest messages (what the model sees as the transcript)
  summary    a short rolling summary of everything older: topics, running jokes, plans, what was asked
             of the persona. Written by the model after a conversation calms down (see ai_buddy).
  pending    messages since the last summary
  last_at    time of the latest message
  nicknames  names the chat calls the persona besides AI_PERSONA_NAME (learned while summarising)
  lore       keyword-triggered entries [{"keys": [...], "text": ...}]: shown only when a keyword comes up
  slept_at   when the chat's memory was last reworked during a long silence ("sleep time")
  backup     the previous state after "forget all", so it can be brought back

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
    return {"history": [], "summary": "", "pending": 0, "last_at": 0.0, "nicknames": [], "title": "", "rules": [],
            "lore": [], "slept_at": 0.0, "backup": None}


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
    """Drop everything remembered about a chat; the old state stays as a backup for restore()."""
    chat_id = int(chat_id)
    old = get(chat_id)
    with _lock:
        backup = {k: old.get(k) for k in ("history", "summary", "nicknames", "lore")}
        backup["at"] = time.time()
        fresh = _empty()
        fresh["title"], fresh["rules"], fresh["backup"] = old.get("title", ""), old.get("rules") or [], backup
        _cache[chat_id] = fresh
        _dirty.add(chat_id)
    flush()


def restore(chat_id, days=30) -> bool:
    """Undo forget() within `days`."""
    chat_id = int(chat_id)
    doc = get(chat_id)
    with _lock:
        backup = doc.get("backup")
        if not backup or time.time() - float(backup.get("at", 0)) > days * 86400:
            return False
        for key in ("history", "summary", "nicknames", "lore"):
            doc[key] = backup.get(key) or ([] if key != "summary" else "")
        doc["backup"] = None
        _dirty.add(chat_id)
    flush()
    return True


def set_lore(chat_id, entries):
    doc = get(chat_id)
    with _lock:
        doc["lore"] = list(entries)
        _dirty.add(int(chat_id))
    flush()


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


_on_sleep = None  # callback(chat_id) after a long silence, once per silence
_on_tick = None   # callback() every loop round (talking first after a silence and the like)


def on_sleep(callback):
    global _on_sleep
    _on_sleep = callback


def on_tick(callback):
    global _on_tick
    _on_tick = callback


def _sleeping_chats(idle_seconds):
    now = time.time()
    with _lock:
        return [c for c, d in _cache.items()
                if float(d.get("last_at") or 0) > float(d.get("slept_at") or 0)
                and now - float(d.get("last_at") or 0) >= idle_seconds]


def chats():
    """Chats whose memory is loaded."""
    with _lock:
        return list(_cache)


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
            sleep = float(getattr(Config, "AI_SLEEP_MINUTES", 90) or 0) * 60
            if _on_sleep is not None and sleep > 0:
                for chat_id in _sleeping_chats(sleep):
                    with _lock:
                        _cache[chat_id]["slept_at"] = time.time()
                        _dirty.add(chat_id)
                    _on_sleep(chat_id)
            if _on_tick is not None:
                _on_tick()
        except Exception as e:
            logger.warning(f"[MEMORY] loop: {e}")


def _start_loop():
    global _loop_started
    with _lock:
        if _loop_started:
            return
        _loop_started = True
    threading.Thread(target=_loop, daemon=True, name="ai-memory").start()
