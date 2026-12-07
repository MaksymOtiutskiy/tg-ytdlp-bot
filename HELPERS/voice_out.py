"""
The bot speaks: text -> voice message, or a round video message ("circle").

Speech, first backend that works:
1. edge-tts (pip package, free, no key; neural voices for most languages).
2. Any OpenAI-compatible /audio/speech API: TTS_BASE_URL, TTS_API_KEY, TTS_MODEL, TTS_VOICE
   (OpenAI tts-1 / gpt-4o-mini-tts, a local server, ...).

  TTS_VOICE      voice name; for edge-tts e.g. uk-UA-OstapNeural, en-US-GuyNeural, ru-RU-DmitryNeural.
                 Empty: picked from the language of the text.
  TTS_RATE       edge-tts speed, e.g. +10% (default +0%)
  TTS_PITCH      edge-tts pitch, e.g. -5Hz (default +0Hz)
  CIRCLE_IMAGE   picture for round video messages (default: the bot's profile photo, else a plain colour)

ffmpeg turns the speech into Opus (voice) or a 384x384 video with a sound wave (circle).
"""

import asyncio
import os
import re
import shutil
import subprocess
import tempfile
import threading

from CONFIG.config import Config
from HELPERS.logger import logger

CIRCLE_SIZE = 384
MAX_SECONDS = 59

# edge-tts voice per language (male, calm); TTS_VOICE overrides
_EDGE_VOICES = {
    "uk": "uk-UA-OstapNeural", "ru": "ru-RU-DmitryNeural", "en": "en-US-GuyNeural", "de": "de-DE-ConradNeural",
    "pl": "pl-PL-MarekNeural", "fr": "fr-FR-HenriNeural", "es": "es-ES-AlvaroNeural", "it": "it-IT-DiegoNeural",
    "pt": "pt-BR-AntonioNeural", "tr": "tr-TR-AhmetNeural", "ar": "ar-SA-HamedNeural", "hi": "hi-IN-MadhurNeural",
    "ja": "ja-JP-KeitaNeural", "zh": "zh-CN-YunxiNeural", "ko": "ko-KR-InJoonNeural",
}
_lock = threading.Lock()
_avatar = {"path": None, "tried": False}


def _cfg(name, default=None):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return default if value in (None, "") else value


def _ffmpeg():
    try:
        from DOWN_AND_UP.ffmpeg import get_ffmpeg_path
        path = get_ffmpeg_path()
        if path:
            return path
    except Exception:
        pass
    return shutil.which("ffmpeg")


def _edge_available() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False


def _api_available() -> bool:
    return bool(_cfg("TTS_BASE_URL") and _cfg("TTS_MODEL"))


def enabled() -> bool:
    return bool(_ffmpeg()) and (_edge_available() or _api_available())


def text_language(text: str) -> str:
    """Rough language of a text, enough to choose a voice."""
    if re.search(r"[іїєґІЇЄҐ]", text):
        return "uk"
    if re.search(r"[ыэъёЫЭЪЁ]", text):
        return "ru"
    if re.search(r"[Ѐ-ӿ]", text):
        from HELPERS import ai_prompts
        code = ai_prompts.language_code()
        return "uk" if code in ("uk", "ua") else "ru"
    if re.search(r"[぀-ヿ]", text):
        return "ja"
    if re.search(r"[一-鿿]", text):
        return "zh"
    if re.search(r"[가-힯]", text):
        return "ko"
    if re.search(r"[؀-ۿ]", text):
        return "ar"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    if re.search(r"[ąęłńśźż]", text, re.IGNORECASE):
        return "pl"
    if re.search(r"[äöüß]", text, re.IGNORECASE):
        return "de"
    if re.search(r"[ğışç]", text, re.IGNORECASE):
        return "tr"
    return "en"


def _edge_voice(text: str, voice: str = "") -> str:
    voice = voice or _cfg("TTS_VOICE", "")
    if voice and re.match(r"^[a-z]{2,3}-[A-Z]{2}-\w+Neural$", voice):
        return voice
    return _EDGE_VOICES.get(text_language(text), "en-US-GuyNeural")


def _speak_edge(text, out_path, voice=""):
    import edge_tts

    async def _run():
        communicate = edge_tts.Communicate(text, _edge_voice(text, voice), rate=_cfg("TTS_RATE", "+0%"),
                                           pitch=_cfg("TTS_PITCH", "+0Hz"))
        await communicate.save(out_path)
    asyncio.run(_run())


def _speak_api(text, out_path, voice=""):
    from openai import OpenAI
    client = OpenAI(base_url=_cfg("TTS_BASE_URL"), api_key=_cfg("TTS_API_KEY", "none"), timeout=120.0, max_retries=1)
    response = client.audio.speech.create(model=_cfg("TTS_MODEL"), voice=voice or _cfg("TTS_VOICE", "alloy"),
                                          input=text, response_format="mp3")
    response.write_to_file(out_path)


def synthesize(text: str, folder: str, voice: str = "", name: str = "speech") -> str:
    """Text -> mp3 in `folder`; returns the path or '' (logged)."""
    text = (text or "").strip()[:4000]
    if not text:
        return ""
    out = os.path.join(folder, name + ".mp3")
    errors = []
    for backend, available in ((_speak_edge, _edge_available()), (_speak_api, _api_available())):
        if not available:
            continue
        try:
            backend(text, out, voice)
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                return out
        except Exception as e:
            errors.append(f"{backend.__name__}: {e}")
    logger.warning(f"[VOICE] speech failed: {'; '.join(errors) or 'no TTS backend (pip install edge-tts)'}"[:400])
    return ""


def _run_ffmpeg(args, timeout=180) -> bool:
    try:
        result = subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *args],
                                capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        logger.warning(f"[VOICE] ffmpeg failed: {e}")
        return False
    if result.returncode != 0:
        logger.warning(f"[VOICE] ffmpeg error: {result.stderr.decode(errors='replace')[-300:]}")
    return result.returncode == 0


def to_voice(audio_path: str, out_path: str) -> bool:
    """Any audio -> Opus in Ogg, what Telegram shows as a voice message."""
    return _run_ffmpeg(["-i", audio_path, "-vn", "-ac", "1", "-c:a", "libopus", "-b:a", "48k", out_path])


def _avatar_path(app) -> str:
    image = _cfg("CIRCLE_IMAGE")
    if image and os.path.isfile(image):
        return image
    with _lock:
        if _avatar["tried"]:
            return _avatar["path"] or ""
        _avatar["tried"] = True
    try:
        me = app.get_me()
        photo = getattr(me, "photo", None)
        if photo is not None:
            path = app.download_media(photo.big_file_id, file_name=os.path.join(tempfile.gettempdir(), "bot_avatar.jpg"))
            _avatar["path"] = path
    except Exception as e:
        logger.info(f"[VOICE] no avatar for circles: {e}")
    return _avatar["path"] or ""


def to_circle(audio_path: str, out_path: str, image: str = "") -> bool:
    """Audio -> square video: the picture (or a plain colour) with a sound wave across the bottom."""
    s = CIRCLE_SIZE
    if image and os.path.isfile(image):
        inputs = ["-loop", "1", "-i", image]
        background = f"[0:v]scale={s}:{s}:force_original_aspect_ratio=increase,crop={s}:{s},setsar=1[bg]"
    else:
        inputs = ["-f", "lavfi", "-i", f"color=c=0x26323d:s={s}x{s}:r=25"]
        background = "[0:v]setsar=1[bg]"
    graph = (f"{background};[1:a]showwaves=s={s}x{s // 4}:mode=cline:colors=white@0.9:rate=25,format=rgba[w];"
             f"[bg][w]overlay=0:{s - s // 4 - s // 8}:shortest=1,format=yuv420p[v]")
    return _run_ffmpeg([*inputs, "-i", audio_path, "-filter_complex", graph, "-map", "[v]", "-map", "1:a",
                        "-r", "25", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-c:a", "aac",
                        "-b:a", "64k", "-t", str(MAX_SECONDS), "-shortest", out_path], timeout=300)


def _duration(path: str) -> int:
    """Length in seconds, read from ffmpeg's report (0 if unknown)."""
    try:
        result = subprocess.run([_ffmpeg(), "-hide_banner", "-i", path], capture_output=True, timeout=30)
        match = re.search(rb"Duration: (\d+):(\d+):(\d+)", result.stderr)
        if match:
            h, m, sec = (int(x) for x in match.groups())
            return max(1, h * 3600 + m * 60 + sec)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return 0


def send_spoken(app, chat_id, text, kind="voice", reply_to=None, thread_id=None, voice="", audio_path="") -> bool:
    """Say `text` (or send `audio_path`) as a voice message or a circle. True when sent."""
    from pyrogram import enums
    from pyrogram.types import ReplyParameters
    if not _ffmpeg():
        logger.warning("[VOICE] ffmpeg not found")
        return False
    folder = tempfile.mkdtemp(prefix="say_")
    try:
        action = enums.ChatAction.RECORD_VIDEO_NOTE if kind == "circle" else enums.ChatAction.RECORD_AUDIO
        try:
            app.send_chat_action(chat_id, action, **({"message_thread_id": thread_id} if thread_id else {}))
        except Exception:
            pass
        source = audio_path or synthesize(text, folder, voice)
        if not source:
            return False
        kwargs = {}
        if reply_to:
            kwargs["reply_parameters"] = ReplyParameters(message_id=reply_to)
        if thread_id:
            kwargs["message_thread_id"] = thread_id
        if kind == "circle":
            out = os.path.join(folder, "circle.mp4")
            if not to_circle(source, out, _avatar_path(app)):
                return False
            app.send_video_note(chat_id, out, duration=_duration(out) or 0, length=CIRCLE_SIZE, **kwargs)
        else:
            out = os.path.join(folder, "voice.ogg")
            if not to_voice(source, out):
                return False
            app.send_voice(chat_id, out, duration=_duration(out) or 0, **kwargs)
        logger.info(f"[VOICE] {chat_id} sent {kind} ({len(text or '')} chars)")
        return True
    except Exception as e:
        logger.warning(f"[VOICE] sending {kind} failed: {e}")
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)
