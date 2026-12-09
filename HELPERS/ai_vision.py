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
"""

import os
import re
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
    if not file_id or not _ffmpeg() or not (ai_client.vision_separate() or ai_client.budget_ok(0.8 if force else 0.5)):
        return ""
    folder = tempfile.mkdtemp(prefix="see-")
    try:
        size = getattr(media, "file_size", 0) or 0
        if kind == "video" and force and getattr(media, "file_id", None) and \
                0 < size <= _setting("AI_VIDEO_MAX_MB", 100) * 1024 * 1024:
            path = app.download_media(media.file_id, file_name=os.path.join(folder, "video"))
            found = analyze_samples(video_samples(path, folder, getattr(media, "duration", 0)),
                                    getattr(message, "caption", None) or "", force=True)
            desc = describe_video_text(found)[:600]
            if desc:
                _store(unique_id, kind, desc)
            return desc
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


# ---------------------------------------------------------------------------
# Videos: four frames in one picture and the first seconds of the sound in words
# ---------------------------------------------------------------------------

def _seconds(path) -> float:
    try:
        out = subprocess.run([_ffmpeg(), "-i", path], capture_output=True, text=True, timeout=30).stderr
        h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
        return int(h) * 3600 + int(m) * 60 + float(s)
    except Exception:
        return 0.0


def _setting(name, default):
    value = getattr(Config, name, None) or os.environ.get(name)
    try:
        return type(default)(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def contact_sheet(path, folder, duration=0) -> str:
    """
    One picture that shows the whole video: frames sampled about every second (several per second for short
    clips, sparser for long ones), near-duplicates dropped (a static shot gives one frame), then up to
    AI_VIDEO_FRAMES of them evenly picked and laid out in a grid, each with its time. A picture costs the
    model the same whatever is on it, so many small frames in one picture are much cheaper than many pictures.
    """
    duration = float(duration or 0) or _seconds(path) or 10.0
    limit = max(4, _setting("AI_VIDEO_FRAMES", 16))
    rate = min(4.0, max(limit * 4 / duration, 1.0)) if duration <= 60 else max(limit * 4 / duration, 0.05)
    cell = _setting("AI_VIDEO_FRAME_PX", 256)
    cmd = [_ffmpeg(), "-loglevel", "error", "-y"]
    if duration > 180:
        cmd += ["-skip_frame", "nokey"]  # long video: key frames are enough and decode much faster
    cmd += ["-i", path, "-vf", f"fps={rate:.4f},mpdecimate=hi=64*24:lo=64*8:frac=0.5,scale={cell}:-2",
            "-fps_mode", "vfr", "-frame_pts", "1", "-q:v", "5", os.path.join(folder, "fr_%d.jpg")]
    subprocess.run(cmd, capture_output=True, timeout=300)
    found = sorted((int(re.sub(r"\D", "", f) or 0), f) for f in os.listdir(folder) if f.startswith("fr_"))
    if not found:
        return ""
    found = _distinct(folder, found)
    if len(found) > limit:  # evenly over the whole video
        found = [found[round(i * (len(found) - 1) / (limit - 1))] for i in range(limit)]
    try:
        from PIL import Image, ImageDraw, ImageFont
        images = [Image.open(os.path.join(folder, f)).convert("RGB") for _, f in found]
        w = cell
        h = max(i.height for i in images)
        cols = 1 if len(images) == 1 else 2 if len(images) <= 4 else 3 if len(images) <= 9 else 4
        rows = (len(images) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w, rows * h), "black")
        try:
            font = ImageFont.load_default(size=max(12, cell // 12))
        except TypeError:
            font = ImageFont.load_default()
        draw = ImageDraw.Draw(sheet)
        for n, ((index, _), image) in enumerate(zip(found, images)):
            x, y = (n % cols) * w, (n // cols) * h
            sheet.paste(image, (x, y + (h - image.height) // 2))
            moment = index / rate
            label = (f"{int(moment) // 60}:{int(moment) % 60:02d}" if duration > 20
                     else f"{int(moment) // 60}:{moment % 60:04.1f}")
            draw.rectangle([x, y, x + len(label) * cell // 20 + 8, y + cell // 10], fill="black")
            draw.text((x + 4, y + 2), label, fill="yellow", font=font)
        out = os.path.join(folder, "frames.jpg")
        sheet.save(out, quality=80)
        return out
    except Exception as e:
        logger.info(f"[VISION] contact sheet failed: {e}")
        return os.path.join(folder, found[len(found) // 2][1])


def _distinct(folder, found):
    """Drop frames that look almost like the previous kept one (16x16 grey thumbnails, mean difference)."""
    try:
        from PIL import Image
    except ImportError:
        return found
    kept, last = [], None
    for item in found:
        try:
            thumb = list(Image.open(os.path.join(folder, item[1])).convert("L").resize((16, 16)).getdata())
        except Exception:
            continue
        if last is None or sum(abs(a - b) for a, b in zip(thumb, last)) / 256 > 6:
            kept.append(item)
            last = thumb
    return kept or found[:1]


def video_samples(path, folder, duration=0) -> dict:
    """Cut what is needed to understand a video: frames.jpg (contact sheet) and audio.mp3 (up to AI_VIDEO_AUDIO_SECONDS of sound)."""
    if not _ffmpeg() or not os.path.isfile(path):
        return {}
    result = {}
    sheet = contact_sheet(path, folder, duration)
    if sheet:
        result["frames"] = sheet
    seconds = int(getattr(Config, "AI_VIDEO_AUDIO_SECONDS", 0) or os.environ.get("AI_VIDEO_AUDIO_SECONDS") or 600)
    if seconds > 0:
        audio = os.path.join(folder, "audio.mp3")
        subprocess.run([_ffmpeg(), "-loglevel", "error", "-y", "-i", path, "-t", str(seconds), "-vn", "-ac", "1",
                        "-ar", "16000", "-b:a", "32k", audio], capture_output=True, timeout=120)
        if os.path.isfile(audio) and os.path.getsize(audio) > 2000:
            result["audio"] = audio
    return result


def _shorten(speech, limit=1200):
    """Transcribing is cheap, the chat model's tokens are not: the start and the end of a long speech."""
    if len(speech) <= limit:
        return speech
    head = speech[:int(limit * 0.75)].rsplit(" ", 1)[0]
    tail = speech[-int(limit * 0.25):].split(" ", 1)[-1]
    return f"{head} … {tail}"


def analyze_samples(samples: dict, caption: str = "", force=False) -> dict:
    """{"frames": what happens, "speech": what is said} from video_samples(); each part only if it works."""
    found = {}
    frames = samples.get("frames")
    if frames and enabled() and (ai_client.vision_separate() or ai_client.budget_ok(0.8 if force else 0.5)):
        with open(frames, "rb") as f:
            desc = ai_client.see(P.SEE_VIDEO_FRAMES.format(caption=P.SEE_CAPTION.format(caption=caption[:200]) if caption else ""),
                                 f.read())
        if desc:
            found["frames"] = " ".join(desc.split())[:300]
    audio = samples.get("audio")
    if audio:
        try:
            from HELPERS import voice_stt
            if voice_stt.stt_enabled():
                speech = " ".join((voice_stt.transcribe(audio) or "").split())
                if len(speech) > 3:
                    found["speech"] = _shorten(speech)
        except Exception as e:
            logger.info(f"[VISION] no speech: {e}")
    if found:
        logger.info(f"[VISION] video: {str(found)[:200]}")
    return found


def describe_video_text(found: dict) -> str:
    parts = [found.get("frames", "")]
    if found.get("speech"):
        parts.append(P.VIDEO_SPEECH.format(speech=found["speech"]))
    return " ".join(p for p in parts if p)
