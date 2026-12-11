"""
Helpers for group-chat behaviour and resource limits.

- is_group_chat: group/supergroup ids are negative in Telegram
- is_supported_url: whether yt-dlp (non-generic extractor) or gallery-dl can handle a link,
  so the bot can stay silent on unrelated links in groups (speedtest, news sites, ...)
- progress_interval: slower progress updates in groups to avoid Telegram flood waits
- download_slot: optional global limit of simultaneous downloads (MAX_CONCURRENT_DOWNLOADS)
"""

import functools
import os
import threading
from contextlib import contextmanager
from urllib.parse import urlparse

from CONFIG.config import Config
from HELPERS.logger import logger


def is_group_chat(chat_id) -> bool:
    try:
        return int(chat_id) < 0
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------------------
# Supported links
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _ytdlp_extractors():
    from yt_dlp.extractor import gen_extractor_classes
    return [ie for ie in gen_extractor_classes() if ie.ie_key() not in ("Generic",)]


def _domain(url: str) -> str:
    domain = urlparse(url).netloc.lower().split("@")[-1].split(":")[0]
    return domain[4:] if domain.startswith("www.") else domain


def _gallerydl_supports(url: str) -> bool:
    try:
        from gallery_dl import extractor as gdl_extractor
        return gdl_extractor.find(url) is not None
    except Exception:
        return False


def _configured_domains() -> set:
    domains = set()
    try:
        from CONFIG.domains import DomainsConfig
        for name in ("GALLERYDL_ONLY_DOMAINS", "GALLERYDL_FALLBACK_DOMAINS", "WHITELIST"):
            for item in getattr(DomainsConfig, name, []) or []:
                if isinstance(item, str) and item:
                    domains.add(item.lower().lstrip(".").removeprefix("www."))
    except Exception:
        pass
    return domains


@functools.lru_cache(maxsize=512)
def is_supported_url(url: str) -> bool:
    """True if a dedicated yt-dlp extractor, gallery-dl, or a configured domain covers the link."""
    if not url:
        return False
    try:
        for ie in _ytdlp_extractors():
            try:
                if ie.suitable(url):
                    return True
            except Exception:
                continue
    except Exception as e:
        # If yt-dlp cannot be inspected, do not block downloads
        logger.warning(f"[GROUP] yt-dlp extractor check failed: {e}")
        return True
    if _gallerydl_supports(url):
        return True
    domain = _domain(url)
    return any(domain == d or domain.endswith("." + d) for d in _configured_domains())


def should_ignore_in_group(chat_id, url: str) -> bool:
    """Groups: ignore links nothing can download, so the bot does not answer every link."""
    if not is_group_chat(chat_id) or not getattr(Config, "GROUP_IGNORE_UNSUPPORTED", True):
        return False
    supported = is_supported_url(url)
    if not supported:
        logger.info(f"[GROUP] Ignoring unsupported link in chat {chat_id}: {url}")
    return not supported


# ---------------------------------------------------------------------------
# Automatic downloads in groups
# ---------------------------------------------------------------------------

DEFAULT_GROUP_FORMAT = "bv*[height<=720]+ba/bv*[height<=720]/b[height<=720]/bv+ba/best"


def group_auto_format(chat_id):
    """Format to use instead of the quality menu in groups, or None to keep the menu."""
    if not is_group_chat(chat_id) or not getattr(Config, "GROUP_AUTO_DOWNLOAD", True):
        return None
    try:
        from HELPERS import chat_settings
        quality = chat_settings.get(chat_id, "quality")
    except Exception:
        quality = None
    if quality == "best":
        return "bv*+ba/best"
    if quality in ("480", "1080"):
        return f"bv*[height<={quality}]+ba/bv*[height<={quality}]/b[height<={quality}]/bv+ba/best"
    return getattr(Config, "GROUP_DEFAULT_FORMAT", None) or DEFAULT_GROUP_FORMAT


# ---------------------------------------------------------------------------
# Compact status: one status message per download, edited instead of re-sent
# ---------------------------------------------------------------------------

def compact_status() -> bool:
    return bool(getattr(Config, "COMPACT_STATUS", True))


def edit_status_or_send(app, chat_id, status_msg, text, message=None):
    """Edit the existing status message; send a new one only if there is none or the edit fails."""
    from HELPERS.safe_messeger import safe_edit_message_text, safe_send_message
    if status_msg is not None and getattr(status_msg, "id", None):
        try:
            result = safe_edit_message_text(chat_id, status_msg.id, text)
            if result is not None:
                return status_msg
        except Exception as e:
            logger.warning(f"[STATUS] Edit failed, sending a new status message: {e}")
    return safe_send_message(chat_id, text, message=message)


# ---------------------------------------------------------------------------
# One status message per request: everything about a link (progress, "trying another way", the error)
# edits it instead of sending new messages, so the chat gets one silent message and the video.
# ---------------------------------------------------------------------------

_status_by_request = {}   # (chat id, id of the message with the link) -> status message id
_preview_by_status = {}   # (chat id, status message id) -> picture shown above the status text
_status_lock = threading.Lock()


def track_status(chat_id, request_id, status_id):
    if chat_id is None or request_id is None or not status_id:
        return
    with _status_lock:
        _status_by_request[(chat_id, request_id)] = status_id
        if len(_status_by_request) > 500:
            _status_by_request.pop(next(iter(_status_by_request)))


def tracked_status(chat_id, request_id, pop=False):
    with _status_lock:
        key = (chat_id, request_id)
        return _status_by_request.pop(key, None) if pop else _status_by_request.get(key)


def set_status_preview(chat_id, status_id, url):
    """Show this picture (the video's cover) above the status text in every later edit."""
    if not status_id or not url or not str(url).startswith("http"):
        return
    with _status_lock:
        _preview_by_status[(chat_id, status_id)] = str(url)
        if len(_preview_by_status) > 500:
            _preview_by_status.pop(next(iter(_preview_by_status)))


def status_preview_kwargs(chat_id, message_id) -> dict:
    with _status_lock:
        url = _preview_by_status.get((chat_id, message_id))
    if not url:
        return {}
    from pyrogram.types import LinkPreviewOptions
    return {"link_preview_options": LinkPreviewOptions(url=url, show_above_text=True, prefer_small_media=True)}


def forget_status(chat_id, status_id):
    with _status_lock:
        _preview_by_status.pop((chat_id, status_id), None)
        for key in [k for k, v in _status_by_request.items() if k[0] == chat_id and v == status_id]:
            _status_by_request.pop(key, None)


def say_in_status(message, text, keep=True) -> bool:
    """Put `text` into the request's status message instead of sending a new one. keep=False: the status
    message becomes this final text and is no longer the status. False when there is no status to edit."""
    from HELPERS.safe_messeger import safe_edit_message_text
    chat_id = getattr(getattr(message, "chat", None), "id", None)
    status_id = tracked_status(chat_id, getattr(message, "id", None))
    if not status_id or not text:
        return False
    with _status_lock:
        _preview_by_status.pop((chat_id, status_id), None)  # the cover no longer fits the text
    try:
        ok = safe_edit_message_text(chat_id, status_id, text) is not None
    except Exception as e:
        logger.warning(f"[STATUS] could not edit the status: {e}")
        ok = False
    if not keep or not ok:
        forget_status(chat_id, status_id)
    return ok


def drop_status(chat_id, request_id):
    """The answer arrived (a video): the status message goes away (deleting does not notify anyone)."""
    from HELPERS.safe_messeger import safe_delete_messages
    status_id = tracked_status(chat_id, request_id, pop=True)
    if status_id:
        forget_status(chat_id, status_id)
        try:
            safe_delete_messages(chat_id=chat_id, message_ids=[status_id], revoke=True)
        except Exception as e:
            logger.warning(f"[STATUS] could not delete status {status_id}: {e}")


def finish_status(chat_id, status_msg_id, success_text):
    """
    End of a download. In groups with compact status the status message is deleted
    (the video itself is the answer); otherwise it is turned into the summary as before.
    """
    from HELPERS.safe_messeger import safe_delete_messages, safe_edit_message_text
    forget_status(chat_id, status_msg_id)
    if status_msg_id and compact_status() and is_group_chat(chat_id):
        try:
            safe_delete_messages(chat_id=chat_id, message_ids=[status_msg_id], revoke=True)
            return
        except Exception as e:
            logger.warning(f"[STATUS] Could not delete status message {status_msg_id}: {e}")
    safe_edit_message_text(chat_id, status_msg_id, success_text)


# ---------------------------------------------------------------------------
# Progress throttling
# ---------------------------------------------------------------------------

def progress_interval(chat_id, minutes_passed: int) -> float:
    """Seconds between progress edits: 3s+ in private chats, GROUP_PROGRESS_INTERVAL+ in groups."""
    if minutes_passed and minutes_passed >= 60:
        return 90.0
    base = 3.0
    if is_group_chat(chat_id):
        try:
            base = max(base, float(getattr(Config, "GROUP_PROGRESS_INTERVAL", 10)))
        except (TypeError, ValueError):
            base = 10.0
    return base + max(0, minutes_passed // 5)


# ---------------------------------------------------------------------------
# Sequential downloads
# ---------------------------------------------------------------------------

_slot_lock = threading.Lock()
_slot_semaphore = None
_slot_size = None
_local = threading.local()


def _semaphore():
    global _slot_semaphore, _slot_size
    try:
        limit = int(getattr(Config, "MAX_CONCURRENT_DOWNLOADS", 0) or 0)
    except (TypeError, ValueError):
        limit = 0
    if limit <= 0:
        return None
    with _slot_lock:
        if _slot_semaphore is None or _slot_size != limit:
            _slot_semaphore = threading.BoundedSemaphore(limit)
            _slot_size = limit
        return _slot_semaphore


def downloads_waiting() -> int:
    return getattr(downloads_waiting, "count", 0)


@contextmanager
def download_slot(on_wait=None):
    """
    Hold one of MAX_CONCURRENT_DOWNLOADS slots for the duration of a download.
    Re-entrant per thread (nested calls such as a gallery-dl fallback do not deadlock).
    on_wait() is called once if the download has to wait in the queue.
    """
    sem = _semaphore()
    depth = getattr(_local, "depth", 0)
    if sem is None or depth > 0:
        _local.depth = depth + 1
        try:
            yield
        finally:
            _local.depth -= 1
        return

    acquired = sem.acquire(blocking=False)
    if not acquired:
        downloads_waiting.count = downloads_waiting() + 1
        try:
            if on_wait:
                try:
                    on_wait()
                except Exception as e:
                    logger.warning(f"[QUEUE] on_wait callback failed: {e}")
            logger.info("[QUEUE] Waiting for a free download slot")
            sem.acquire()
        finally:
            downloads_waiting.count = max(0, downloads_waiting() - 1)
    _local.depth = 1
    try:
        yield
    finally:
        _local.depth = 0
        sem.release()


def queued(func):
    """Decorator: run a download function inside download_slot, telling the chat if it has to wait."""
    @functools.wraps(func)
    def wrapper(app, message, *args, **kwargs):
        def _notify():
            try:
                from CONFIG.messages import safe_get_messages
                from HELPERS.safe_messeger import safe_send_message
                chat_id = message.chat.id
                text = getattr(safe_get_messages(chat_id), "DOWNLOAD_QUEUED_MSG",
                               "⏳ Another download is in progress. Your link is queued and will start automatically.")
                safe_send_message(chat_id, text, message=message)
            except Exception as e:
                logger.warning(f"[QUEUE] Failed to send queue notice: {e}")

        with download_slot(on_wait=_notify):
            return func(app, message, *args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Pause ("go have a smoke"): stop downloading links in a group for a while
# ---------------------------------------------------------------------------

import time as _time

_pauses = {}          # chat_id -> unix time until (0 = until /resume)
_pauses_loaded = set()


def _load_pause(chat_id):
    if chat_id in _pauses_loaded:
        return
    _pauses_loaded.add(chat_id)
    try:
        from HELPERS import state_store
        value = state_store.kv_get(f"pause:{chat_id}")
        if value is not None:
            _pauses[chat_id] = float(value)
    except Exception as e:
        logger.debug(f"[PAUSE] load failed: {e}")


def _store_pause(chat_id, value):
    try:
        from HELPERS import state_store
        if state_store.enabled():
            threading.Thread(target=state_store.kv_set, args=(f"pause:{chat_id}", value), daemon=True).start()
    except Exception as e:
        logger.debug(f"[PAUSE] save failed: {e}")


def pause_group(chat_id, minutes=None):
    """Pause link downloads. minutes None/0 = until resume_group()."""
    until = _time.time() + float(minutes) * 60 if minutes else 0.0
    _pauses[chat_id] = until
    _pauses_loaded.add(chat_id)
    _store_pause(chat_id, until)
    logger.info(f"[PAUSE] chat {chat_id} paused " + (f"for {minutes} min" if minutes else "until resumed"))
    return until


def resume_group(chat_id):
    was = paused_until(chat_id) is not None
    _pauses.pop(chat_id, None)
    _pauses_loaded.add(chat_id)
    _store_pause(chat_id, None)
    logger.info(f"[PAUSE] chat {chat_id} resumed")
    return was


def paused_until(chat_id):
    """None if not paused; 0.0 if paused until resumed; otherwise the unix time the pause ends."""
    _load_pause(chat_id)
    until = _pauses.get(chat_id)
    if until is None:
        return None
    if until and until <= _time.time():
        _pauses.pop(chat_id, None)
        _store_pause(chat_id, None)
        return None
    return until


def is_group_paused(chat_id) -> bool:
    return is_group_chat(chat_id) and paused_until(chat_id) is not None


def _parse_minutes(text):
    """'/pause', '/pause 30', '/pause 2h', '/pause 1д' -> minutes (None = until /resume)."""
    import re
    parts = (text or "").split(maxsplit=1)
    if len(parts) < 2:
        return int(getattr(Config, "PAUSE_DEFAULT_MINUTES", 0) or 0) or None
    match = re.match(r"(\d+)\s*([hгд]|год|ч|d|m|хв|мин)?", parts[1].strip().lower())
    if not match:
        return None
    value, unit = int(match.group(1)), (match.group(2) or "m")
    if unit in ("h", "г", "год", "ч"):
        value *= 60
    elif unit in ("d", "д"):
        value *= 1440
    return value or None


def pause_command(app, message):
    """/pause [30 | 2h | 1d] and /resume in a group."""
    from CONFIG.messages import safe_get_messages
    from HELPERS.safe_messeger import safe_send_message
    chat_id = message.chat.id
    text = (message.text or "").strip()
    messages = safe_get_messages(chat_id)
    if text.lower().startswith("/resume"):
        resume_group(chat_id)
        reply = getattr(messages, "GROUP_RESUMED_MSG", "▶️ Back to work: links are downloaded again.")
    else:
        minutes = _parse_minutes(text)
        until = pause_group(chat_id, minutes)
        if until:
            reply = getattr(messages, "GROUP_PAUSED_FOR_MSG", "⏸ Smoke break: links are not downloaded until {time}. /resume to come back earlier.")
            reply = reply.replace("{time}", _time.strftime("%H:%M", _time.localtime(until)))
        else:
            reply = getattr(messages, "GROUP_PAUSED_MSG", "⏸ Smoke break: links are not downloaded until /resume.")
    safe_send_message(chat_id, reply, message=message)


# ---------------------------------------------------------------------------
# Links on/off: the bot only chats and does not download links (for example when another
# downloader bot serves the group). /links off | /links on, admins only, kept in the database.
# ---------------------------------------------------------------------------

def links_enabled(chat_id) -> bool:
    if not is_group_chat(chat_id):
        return True
    from HELPERS import chat_settings
    return bool(chat_settings.get(chat_id, "links"))


def set_links(chat_id, on: bool):
    from HELPERS import chat_settings
    chat_settings.set(chat_id, "links", bool(on))


def links_command(app, message):
    """/links off | /links on | /links (status). Admins only."""
    from CONFIG.messages import safe_get_messages
    from HELPERS.safe_messeger import safe_send_message
    chat_id = message.chat.id
    messages = safe_get_messages(chat_id)
    sender = getattr(message, "from_user", None)
    parts = (message.text or "").split()
    arg = parts[1].lower() if len(parts) > 1 else ""
    if arg in ("on", "off", "вкл", "викл", "выкл"):
        if not may_change_settings(app, message, strict=True):
            safe_send_message(chat_id, messages.GROUP_LINKS_ADMIN_ONLY_MSG, message=message)
            return
        set_links(chat_id, arg in ("on", "вкл"))
    if links_enabled(chat_id):
        text = getattr(messages, "GROUP_LINKS_ON_MSG", "🔗 Links are downloaded. /links off to only chat.")
    else:
        text = getattr(messages, "GROUP_LINKS_OFF_MSG", "🔕 Links are not downloaded here, the bot only chats. /links on to turn it back.")
    safe_send_message(chat_id, text, message=message)


# ---------------------------------------------------------------------------
# Who may change the bot's settings in a group (GROUP_SETTINGS_BY, chosen in /setup):
#   "all" (default)  anyone may /pause, /resume, /nsfw; /links stays with the bot's admins
#   "admins"         only the bot's admins and the group's own admins
# ---------------------------------------------------------------------------

def settings_rule() -> str:
    value = str(getattr(Config, "GROUP_SETTINGS_BY", None) or os.environ.get("GROUP_SETTINGS_BY") or "all")
    return "admins" if value.strip().lower() in ("admins", "admin", "admins_only") else "all"


def is_group_admin(app, chat_id, user_id) -> bool:
    try:
        from pyrogram import enums
        status = app.get_chat_member(chat_id, user_id).status
        return status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)
    except Exception:
        return False


def may_change_settings(app, message, strict=False) -> bool:
    """strict: a setting only admins change even under "all" (/links)."""
    user = getattr(message, "from_user", None)
    if user is None:  # anonymous group admin posting as the group
        return getattr(getattr(message, "sender_chat", None), "id", None) == message.chat.id
    if int(user.id) in (getattr(Config, "ADMIN", None) or []):
        return True
    if strict and settings_rule() == "all":
        return False
    if settings_rule() == "all":
        return True
    return is_group_admin(app, message.chat.id, user.id)
