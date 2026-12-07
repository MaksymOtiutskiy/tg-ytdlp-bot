"""
/catchup [N] - re-check the last N messages of a group for links the bot has not answered yet
(for example links posted while the bot was offline) and download them one by one.

Bots cannot read chat history, but they can fetch messages by id, so the command walks
the ids just before the /catchup message. Admins only (Config.ADMIN).
"""

import re
import threading

from pyrogram import enums

from CONFIG.config import Config
from CONFIG.messages import safe_get_messages
from HELPERS.group_helpers import is_group_chat, should_ignore_in_group
from HELPERS.logger import logger
from HELPERS.safe_messeger import safe_send_message, safe_edit_message_text, safe_delete_messages

_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_MEDIA_ATTRS = ("video", "audio", "photo", "document", "animation", "voice", "video_note")
_running = set()
_running_lock = threading.Lock()
_stop_at = {}  # chat id -> time a stop was asked ("stop" in words, /stop, smoke break)


def request_stop(chat_id):
    """Stop queued downloads in this chat (catch-up and downloads the AI started)."""
    import time
    _stop_at[chat_id] = time.time()
    logger.info(f"[STOP] chat {chat_id}: queued downloads stopped")


def stop_requested(chat_id, since) -> bool:
    """True if a stop was asked after `since`, or the chat went on a smoke break."""
    if _stop_at.get(chat_id, 0) >= since:
        return True
    try:
        from HELPERS.group_helpers import is_group_paused
        return bool(is_group_paused(chat_id))
    except Exception:
        return False


def stop_command(app, message):
    """/stop: stop queued downloads in the group."""
    chat_id = message.chat.id
    busy = chat_id in _running
    request_stop(chat_id)
    try:
        from HELPERS.ai_buddy import has_jobs
        busy = busy or has_jobs(chat_id)
    except Exception:
        pass
    text = _msg(chat_id, "STOP_DONE_MSG" if busy else "STOP_IDLE_MSG", "⏹")
    safe_send_message(chat_id, text, message=message)


def _msg(chat_id, key, default, **kwargs):
    text = getattr(safe_get_messages(chat_id), key, None) or default
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError, ValueError):
        return text


def _is_delivered_media(m) -> bool:
    """A real answer: media without inline buttons (a thumbnail with quality buttons is only a menu)."""
    if getattr(m, "reply_markup", None) is not None and getattr(m, "photo", None):
        return False
    return any(getattr(m, attr, None) for attr in _MEDIA_ATTRS)


def _bot_id(app):
    me = getattr(app, "me", None)
    if me is None:
        try:
            me = app.get_me()
        except Exception:
            return None
    return getattr(me, "id", None)


def _fetch(app, chat_id, ids):
    """Fetch messages by id in batches of 200 (Telegram limit)."""
    result = []
    for start in range(0, len(ids), 200):
        batch = ids[start:start + 200]
        try:
            msgs = app.get_messages(chat_id, batch)
            if not isinstance(msgs, list):
                msgs = [msgs]
            result.extend(m for m in msgs if m is not None and not getattr(m, "empty", False))
        except Exception as e:
            logger.warning(f"[CATCHUP] get_messages failed for {batch[0]}..{batch[-1]}: {e}")
    return result


def find_unanswered_links(app, chat_id, before_id, count):
    """Messages with links among the `count` messages before `before_id` that have no media reply from the bot."""
    ids = list(range(max(1, before_id - count), before_id))
    messages = _fetch(app, chat_id, ids)
    bot_id = _bot_id(app)

    answered = set()
    for m in messages:
        sender = getattr(m, "from_user", None)
        reply_to = getattr(m, "reply_to_message_id", None)
        if reply_to is None:
            reply_to = getattr(getattr(m, "reply_to_message", None), "id", None)
        is_bot = sender is not None and (getattr(sender, "is_self", False) or (bot_id and sender.id == bot_id))
        if is_bot and reply_to and _is_delivered_media(m):
            answered.add(reply_to)

    pending = []
    for m in messages:
        sender = getattr(m, "from_user", None)
        if sender is not None and (getattr(sender, "is_bot", False) or (bot_id and sender.id == bot_id)):
            continue
        text = getattr(m, "text", None) or ""
        if not text or text.startswith("/") or m.id in answered:
            continue
        match = _URL_RE.search(text)
        if not match:
            continue
        if should_ignore_in_group(chat_id, match.group(0)):
            continue
        pending.append(m)
    return sorted(pending, key=lambda x: x.id)


def _process_link_message(app, msg):
    """Same path as a fresh link in a group: gallery-dl router, then yt-dlp, then gallery-dl fallback."""
    from URL_PARSERS.engine_router import route_if_gallerydl_only
    from URL_PARSERS.video_extractor import video_url_extractor
    try:
        if route_if_gallerydl_only(app, msg):
            return
        video_url_extractor(app, msg)
    except Exception as e:
        logger.error(f"[CATCHUP] yt-dlp path failed for message {msg.id}: {e}")
        try:
            from COMMANDS.image_cmd import image_command
            from HELPERS.safe_messeger import fake_message
            from URL_PARSERS.tags import extract_url_range_tags
            url = extract_url_range_tags(msg.text)[0]
            if url:
                fake = fake_message(f"/img {url}", msg.chat.id, original_chat_id=msg.chat.id,
                                    message_thread_id=getattr(msg, "message_thread_id", None), original_message=msg)
                image_command(app, fake)
        except Exception as e2:
            logger.error(f"[CATCHUP] gallery-dl fallback failed for message {msg.id}: {e2}")


def _run(app, message, count):
    chat_id = message.chat.id
    status = None
    try:
        status = safe_send_message(chat_id, _msg(chat_id, "CATCHUP_SCANNING_MSG",
                                                 "🔎 Checking the last {count} messages for missed links...", count=count),
                                   message=message)
        pending = find_unanswered_links(app, chat_id, message.id, count)
        status_id = getattr(status, "id", None)
        if not pending:
            if status_id:
                safe_edit_message_text(chat_id, status_id, _msg(chat_id, "CATCHUP_NOTHING_MSG",
                                                                "✅ No missed links found."))
            return
        # Batch: the AI buddy gives (at most) one summary for all these videos, not a comment on each
        from HELPERS.ai_buddy import batch
        import time
        started = time.time()
        with batch(app, message, len(pending) > 1):
            for index, msg in enumerate(pending, 1):
                if stop_requested(chat_id, started):
                    logger.info(f"[CATCHUP] chat={chat_id} stopped at {index}/{len(pending)}")
                    break
                if status_id:
                    safe_edit_message_text(chat_id, status_id, _msg(chat_id, "CATCHUP_PROGRESS_MSG",
                                                                    "🔄 Missed links: {done}/{total}", done=index, total=len(pending)))
                logger.info(f"[CATCHUP] chat={chat_id} processing message {msg.id}")
                _process_link_message(app, msg)
        if status_id:
            safe_edit_message_text(chat_id, status_id, _msg(chat_id, "CATCHUP_DONE_MSG",
                                                            "✅ Missed links processed: {total}", total=len(pending)))
    except Exception as e:
        logger.error(f"[CATCHUP] failed in chat {chat_id}: {e}")
        if status is not None and getattr(status, "id", None):
            safe_edit_message_text(chat_id, status.id, _msg(chat_id, "CATCHUP_ERROR_MSG",
                                                            "❌ Catch-up failed: {error}", error=e))
    finally:
        with _running_lock:
            _running.discard(chat_id)
        # Do not leave the summary hanging around in the group
        try:
            if status is not None and getattr(status, "id", None):
                from HELPERS.safe_messeger import schedule_delete_message
                schedule_delete_message(chat_id, status.id, delete_after_seconds=30)
        except Exception:
            pass
        try:
            safe_delete_messages(chat_id=chat_id, message_ids=[message.id], revoke=True)
        except Exception:
            pass


def catchup_command(app, message):
    chat_id = message.chat.id
    sender = getattr(message, "from_user", None)
    if not is_group_chat(chat_id) or sender is None or int(sender.id) not in getattr(Config, "ADMIN", []):
        safe_send_message(chat_id, _msg(chat_id, "CATCHUP_ADMIN_ONLY_MSG",
                                        "⛔ /catchup works in groups and only for bot admins."), message=message)
        return

    default = int(getattr(Config, "CATCHUP_DEFAULT", 20) or 20)
    maximum = int(getattr(Config, "CATCHUP_MAX", 200) or 200)
    parts = (message.text or "").split()
    count = default
    if len(parts) > 1 and parts[1].isdigit():
        count = int(parts[1])
    count = max(1, min(count, maximum))

    with _running_lock:
        if chat_id in _running:
            safe_send_message(chat_id, _msg(chat_id, "CATCHUP_ALREADY_RUNNING_MSG",
                                            "⏳ Catch-up is already running in this chat."), message=message)
            return
        _running.add(chat_id)

    # Long work goes to its own thread so the handler worker is free again
    threading.Thread(target=_run, args=(app, message, count), daemon=True, name=f"catchup-{chat_id}").start()
