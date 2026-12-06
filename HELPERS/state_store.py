"""
Persistent state in MongoDB, so a free host with an ephemeral disk (Render) keeps it across restarts.

- Small settings files: users/<chat>/*.txt|*.json (language, format, keyboard, subs, args, ...) and
  the local video cache dump.json. They are restored before the bot starts and synced back
  every STATE_SYNC_INTERVAL seconds and on shutdown.
- A key/value store for the AI buddy (sticker/GIF pools, persona traits fallback).

Enabled when DATABASE_URL (or MONGODB_URI) is set. Cookies and download folders are never stored.

Command line (used by docker-entrypoint.sh):  python -m HELPERS.state_store restore
"""

import functools
import logging
import os
import sys
import threading
import time

logger = logging.getLogger("state_store")

_FILE_MAX_BYTES = 4 * 1024 * 1024       # dump.json may grow
_SETTINGS_MAX_BYTES = 64 * 1024
_SKIP_NAMES = ("cookie", "flood_wait", "do_not_delete_me", ".lock")
_lock = threading.Lock()
_synced = {}  # path -> (mtime, size) last uploaded


def _url():
    return os.environ.get("DATABASE_URL") or os.environ.get("MONGODB_URI") or os.environ.get("MONGO_URL")


def enabled() -> bool:
    url = _url() or ""
    return url.startswith("mongodb://") or url.startswith("mongodb+srv://")


@functools.lru_cache(maxsize=1)
def _db():
    from pymongo import MongoClient
    client = MongoClient(_url(), serverSelectionTimeoutMS=10000, connectTimeoutMS=10000, appname="tg-ytdlp-bot")
    return client[os.environ.get("MONGO_DB", "tg_ytdlp_bot")]


# ---------------------------------------------------------------------------
# Key / value
# ---------------------------------------------------------------------------

def kv_get(key, default=None):
    if not enabled():
        return default
    try:
        doc = _db()["kv"].find_one({"_id": key})
        return doc["value"] if doc and "value" in doc else default
    except Exception as e:
        logger.warning(f"[STATE] kv_get {key} failed: {e}")
        return default


def kv_set(key, value):
    if not enabled():
        return False
    try:
        _db()["kv"].replace_one({"_id": key}, {"_id": key, "value": value, "updated": time.time()}, upsert=True)
        return True
    except Exception as e:
        logger.warning(f"[STATE] kv_set {key} failed: {e}")
        return False


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------

def _tracked_files(root="."):
    paths = []
    cache = os.path.join(root, "dump.json")
    if os.path.isfile(cache):
        paths.append("dump.json")
    users = os.path.join(root, "users")
    if os.path.isdir(users):
        for chat in os.listdir(users):
            folder = os.path.join(users, chat)
            if not os.path.isdir(folder):
                continue
            for name in os.listdir(folder):
                low = name.lower()
                if not (low.endswith(".txt") or low.endswith(".json")) or any(s in low for s in _SKIP_NAMES):
                    continue
                path = os.path.join(folder, name)
                if os.path.isfile(path) and os.path.getsize(path) <= _SETTINGS_MAX_BYTES:
                    paths.append(os.path.relpath(path, root).replace(os.sep, "/"))
    return paths


_writer = {"on": True}


def set_writer(on: bool):
    """Failover: only the instance that runs the bot may write its files to the database."""
    _writer["on"] = bool(on)


def sync(force=False):
    """Upload changed tracked files. Returns how many were written."""
    if not enabled() or not _writer["on"]:
        return 0
    written = 0
    with _lock:
        try:
            col = _db()["files"]
            for rel in _tracked_files():
                try:
                    stat = os.stat(rel)
                except OSError:
                    continue
                sig = (stat.st_mtime, stat.st_size)
                if not force and _synced.get(rel) == sig:
                    continue
                if stat.st_size > _FILE_MAX_BYTES:
                    logger.warning(f"[STATE] {rel} is too big to store ({stat.st_size} bytes)")
                    continue
                with open(rel, "rb") as f:
                    data = f.read()
                col.replace_one({"_id": rel}, {"_id": rel, "data": data, "mtime": stat.st_mtime}, upsert=True)
                _synced[rel] = sig
                written += 1
        except Exception as e:
            logger.warning(f"[STATE] sync failed: {e}")
    if written:
        logger.info(f"[STATE] synced {written} file(s) to MongoDB")
    return written


def restore():
    """Write stored files back to disk (fresh container). Returns how many were restored."""
    if not enabled():
        return 0
    restored = 0
    try:
        for doc in _db()["files"].find({}):
            rel = str(doc["_id"])
            if rel.startswith("/") or ".." in rel.split("/"):
                continue
            folder = os.path.dirname(rel)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(rel, "wb") as f:
                f.write(bytes(doc["data"]))
            stat = os.stat(rel)
            _synced[rel] = (stat.st_mtime, stat.st_size)
            restored += 1
    except Exception as e:
        logger.warning(f"[STATE] restore failed: {e}")
    logger.info(f"[STATE] restored {restored} file(s) from MongoDB")
    return restored


_sync_thread = None


def start_sync_loop():
    global _sync_thread
    if not enabled() or _sync_thread is not None:
        return
    interval = int(os.environ.get("STATE_SYNC_INTERVAL", "300") or 300)

    def _loop():
        while True:
            time.sleep(max(30, interval))
            sync()

    _sync_thread = threading.Thread(target=_loop, daemon=True, name="state-sync")
    _sync_thread.start()
    logger.info(f"[STATE] MongoDB sync every {interval}s")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    command = sys.argv[1] if len(sys.argv) > 1 else "restore"
    if not enabled():
        print("[STATE] DATABASE_URL is not set, nothing to do")
        sys.exit(0)
    if command == "restore":
        print(f"[STATE] restored {restore()} file(s)")
    elif command == "sync":
        print(f"[STATE] synced {sync(force=True)} file(s)")
