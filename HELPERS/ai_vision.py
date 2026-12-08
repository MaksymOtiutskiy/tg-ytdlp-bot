"""
What is in a picture, sticker or GIF, in words the persona can read.

Each file is looked at once: the description is cached by Telegram's file_unique_id (RAM + MongoDB
"ai_media"), so a sticker the chat sends every day costs one vision request ever.

- photo: the picture itself;
- static sticker (webp): the picture; animated sticker (tgs): its emoji and set name, no request;
- GIF / video sticker: four frames tiled into one picture (one request shows the motion);
- video / video message: its thumbnail.

A picture costs about the same as a whole chat request (~1300 tokens on qwen), so new files are
described only while the token budget allows it (AI_VISION=off turns it off).

The approach (describe once, cache by file, show it in history as "[sticker: ...]", frames of a GIF in one
picture) follows MaiBot's image and emoji managers (github.com/MaiM-with-u/MaiBot, GPL-3.0).
"""

import os
import shutil
import subprocess
import tempfile
import threading
import time

from CONFIG.config import Config
from HELPERS import ai_client
from HELPERS import ai_prompts as P
from HELPERS.logger import logger

_cache = {}  # file_unique_id -> description
_lock = threading.Lock()


def enabled() -> bool:
    value = str(getattr(Config, "AI_VISION", "") or os.environ.get("AI_VISION", "on")).strip().lower()
    return value not in ("off", "0", "no", "false") and ai_client.configured()


def _collection():
    from HELPERS import state_store
    if not state_store.enabled():
        return None
    try:
        return state_store._db()["ai_media"]
    except Exception:
        return None


def cached(unique_id) -> str:
    """The description if this file was seen before ('' otherwise), without asking the model."""
    if not unique_id:
        return ""
    with _lock:
        if unique_id in _cache:
            return _cache[unique_id]
    coll = _collection()
    if coll is not None:
        try:
            doc = coll.find_one({"_id": unique_id})
            if doc and doc.get("desc"):
                with _lock:
                    _cache[unique_id] = doc["desc"]
                return doc["desc"]
        except Exception as e:
            logger.debug(f"[VISION] cache read failed: {e}")
    return ""


def _store(unique_id, kind, desc):
    with _lock:
        _cache[unique_id] = desc
    coll = _collection()
    if coll is not None:
        try:
            coll.replace_one({"_id": unique_id}, {"_id": unique_id, "kind": kind, "desc": desc, "at": time.time()},
                             upsert=True)
        except Exception as e:
            logger.debug(f"[VISION] cache write failed: {e}")


def _media(message):
    """(kind, media object, file to download, duration, extra) for what the message carries, or None."""
    photo = getattr(message, "photo", None)
    if photo is not None:
        return "photo", photo, photo.file_id, 0, ""
    sticker = getattr(message, "sticker", None)
    if sticker is not None:
        extra = P.SEE_STICKER_EMOJI.format(emoji=sticker.emoji) if getattr(sticker, "emoji", None) else ""
        if getattr(sticker, "is_animated", False):  # lottie: look at its thumbnail instead
            thumbs = getattr(sticker, "thumbs", None) or []
            return ("sticker", sticker, thumbs[0].file_id, 0, extra) if thumbs else ("sticker_tgs", sticker, None, 0, extra)
        return ("gif" if getattr(sticker, "is_video", False) else "sticker"), sticker, sticker.file_id, 3, extra
    animation = getattr(message, "animation", None)
    if animation is not None:
        return "gif", animation, animation.file_id, getattr(animation, "duration", 0) or 3, ""
    for attr in ("video", "video_note"):
        video = getattr(message, attr, None)
        if video is not None:
            thumbs = getattr(video, "thumbs", None) or []
            return ("video", video, thumbs[0].file_id, 0, "") if thumbs else None
    return None


def _ffmpeg():
    return shutil.which("ffmpeg")


def _to_jpeg(path, kind, duration, folder) -> bytes:
    out = os.path.join(folder, "see.jpg")
    if kind == "gif":
        fps = 4.0 / max(1.0, float(duration or 3))
        vf = f"fps={fps:.3f},scale=320:320:force_original_aspect_ratio=decrease,pad=320:320:-1:-1:color=white,tile=2x2"
    else:
        vf = "scale=640:640:force_original_aspect_ratio=decrease"
    # webp/webm stickers are transparent: put them on white so the model sees the drawing
    cmd = [_ffmpeg(), "-loglevel", "error", "-y", "-i", path, "-vf", vf, "-frames:v", "1", "-q:v", "4", out]
    subprocess.run(cmd, capture_output=True, timeout=60)
    if not os.path.isfile(out):
        return b""
    with open(out, "rb") as f:
        return f.read()


def describe(app, message, force=False) -> str:
    """
    Words for the picture in the message ('' if there is none, vision is off, or there is no budget).
    force=True: the persona is about to answer this very message, so look even on a tight budget.
    """
    found = _media(message)
    if not found or not enabled():
        return ""
    kind, media, file_id, duration, extra = found
    unique_id = getattr(media, "file_unique_id", None)
    known = cached(unique_id)
    if known:
        return known
    if kind == "sticker_tgs":
        title = getattr(media, "set_name", "") or ""
        return P.SEE_TGS.format(emoji=getattr(media, "emoji", "") or "", set=title).strip()
    if not file_id or not _ffmpeg() or not ai_client.budget_ok(0.8 if force else 0.5):
        return ""
    folder = tempfile.mkdtemp(prefix="see-")
    try:
        path = app.download_media(file_id, file_name=os.path.join(folder, "media"))
        jpeg = _to_jpeg(path, kind, duration, folder) if path else b""
        if not jpeg:
            return ""
        prompt = {"photo": P.SEE_PHOTO, "sticker": P.SEE_STICKER, "gif": P.SEE_GIF, "video": P.SEE_VIDEO}[kind]
        caption = (getattr(message, "caption", None) or "")[:200]
        desc = ai_client.see(prompt.format(extra=extra, caption=P.SEE_CAPTION.format(caption=caption) if caption else ""),
                             jpeg)
        desc = " ".join((desc or "").split())[:300]
        if desc:
            _store(unique_id, kind, desc)
            logger.info(f"[VISION] {kind}: {desc[:150]}")
        return desc
    except Exception as e:
        logger.info(f"[VISION] {kind} not described: {e}")
        return ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)
