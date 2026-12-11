"""
Voice messages and video notes (allowed groups, and private chats with the AI persona) -> text (any OpenAI-compatible
/audio/transcriptions API: Groq Whisper, OpenAI, a local whisper server, ...).

  STT_BASE_URL   e.g. https://api.groq.com/openai/v1
  STT_API_KEY    key for that service
  STT_MODEL      e.g. whisper-large-v3-turbo (Groq)
  STT_LANGUAGE   optional hint, e.g. uk
  STT_REPLY      0 (default): the voice only reaches the AI buddy (it hears it); 1: also reply with its text

The transcript is also given to the AI buddy as if the person had typed it.
"""

import functools
import os
import tempfile
import threading

from CONFIG.config import Config
from HELPERS.logger import logger


def _cfg(name, default=None):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return value if value not in (None, "") else default


_GROQ = "https://api.groq.com/openai/v1"


def _stt_key():
    key = _cfg("STT_API_KEY")
    if key:
        return key
    # The same Groq key as the AI buddy, when the AI runs on Groq
    if (_cfg("AI_BASE_URL") or "").rstrip("/") == _GROQ or str(_cfg("AI_API_KEY") or "").startswith("gsk_"):
        return _cfg("AI_API_KEY")
    return None


def _stt_base_url():
    return _cfg("STT_BASE_URL") or (_GROQ if str(_stt_key() or "").startswith("gsk_") else None)


def _stt_model():
    return _cfg("STT_MODEL") or ("whisper-large-v3-turbo" if _stt_base_url() == _GROQ else None)


def stt_enabled() -> bool:
    return bool(_stt_base_url() and _stt_model())


@functools.lru_cache(maxsize=1)
def _client():
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    from openai import OpenAI
    return OpenAI(base_url=_stt_base_url(), api_key=_stt_key() or "none", timeout=120.0, max_retries=2)


def transcribe(path: str) -> str:
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    import openai
    kwargs = {}
    if _cfg("STT_LANGUAGE"):
        kwargs["language"] = _cfg("STT_LANGUAGE")
    try:
        with open(path, "rb") as f:
            result = _client().audio.transcriptions.create(model=_stt_model(), file=f, **kwargs)
    except openai.AuthenticationError:
        logger.error("[STT] Invalid STT_API_KEY")
        return ""
    except openai.APIStatusError as e:
        logger.error(f"[STT] API error {e.status_code}: {e.message}")
        return ""
    except openai.APIConnectionError as e:
        logger.error(f"[STT] Connection error: {e}")
        return ""
    return (getattr(result, "text", "") or "").strip()


def _job(app, message):
    from HELPERS.ai_buddy import observe_group_message, observe_private_message
    private = getattr(message.chat, "id", 0) > 0
    media = getattr(message, "voice", None) or getattr(message, "video_note", None)
    if media is None:
        return
    sender = getattr(message, "from_user", None)
    if sender is not None and (getattr(sender, "is_self", False) or getattr(sender, "is_bot", False)):
        return  # its own voice (or another bot's) comes back as an update: nothing to transcribe
    max_seconds = int(_cfg("STT_MAX_SECONDS", 600) or 600)
    if getattr(media, "duration", 0) and media.duration > max_seconds:
        return
    folder = tempfile.mkdtemp(prefix="stt_")
    path = None
    try:
        ext = ".ogg" if getattr(message, "voice", None) else ".mp4"
        path = app.download_media(message, file_name=os.path.join(folder, "voice" + ext))
        if not path:
            return
        text = transcribe(path)
        if not text:
            return
        logger.info(f"[STT] chat={message.chat.id} message={message.id}: {len(text)} chars")
        if private:
            observe_private_message(app, message, text=text)
            return
        if str(_cfg("STT_REPLY", "0")).lower() in ("1", "true", "yes", "on"):
            from pyrogram.types import ReplyParameters
            kwargs = {"reply_parameters": ReplyParameters(message_id=message.id)}
            if getattr(message, "message_thread_id", None):
                kwargs["message_thread_id"] = message.message_thread_id
            try:
                app.send_message(message.chat.id, f"🎙 <i>{_escape(text)[:3900]}</i>", **kwargs)
            except Exception as e:
                logger.warning(f"[STT] Failed to send transcript: {e}")
        observe_group_message(app, message, text=text, source="voice")
    except Exception as e:
        logger.error(f"[STT] Failed to transcribe: {e}")
    finally:
        try:
            if path and os.path.exists(path):
                os.remove(path)
            os.rmdir(folder)
        except OSError:
            pass


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def handle_voice(app, message):
    """Entry point from the group handler; work happens in a background thread."""
    if not stt_enabled():
        return
    threading.Thread(target=_job, args=(app, message), daemon=True, name="stt").start()
