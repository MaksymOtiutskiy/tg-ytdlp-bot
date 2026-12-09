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


def gemini_key() -> str:
    """GEMINI_API_KEY (or AI_VISION_API_KEY when the vision service is Google's)."""
    key = _cfg("GEMINI_API_KEY", "")
    if not key and "googleapis.com" in str(_cfg("AI_VISION_BASE_URL", "") or "googleapis.com"):
        key = _cfg("AI_VISION_API_KEY", "")
    return key or ""


def _gemini_available() -> bool:
    return bool(gemini_key()) and str(_cfg("TTS_PROVIDER", "auto")).lower() in ("auto", "gemini")


def enabled() -> bool:
    return bool(_ffmpeg()) and (_gemini_available() or _edge_available() or _api_available())


# Gemini's prebuilt voices with their character, for the persona to choose from
GEMINI_VOICES = {
    "Zephyr": "bright", "Puck": "upbeat", "Charon": "informative", "Kore": "firm", "Fenrir": "excitable",
    "Leda": "youthful", "Orus": "firm", "Aoede": "breezy", "Callirrhoe": "easy-going", "Autonoe": "bright",
    "Enceladus": "breathy", "Iapetus": "clear", "Umbriel": "easy-going", "Algieba": "smooth", "Despina": "smooth",
    "Erinome": "clear", "Algenib": "gravelly", "Rasalgethi": "informative", "Laomedeia": "upbeat",
    "Achernar": "soft", "Alnilam": "firm", "Schedar": "even", "Gacrux": "mature", "Pulcherrima": "forward",
    "Achird": "friendly", "Zubenelgenubi": "casual", "Vindemiatrix": "gentle", "Sadachbia": "lively",
    "Sadaltager": "knowledgeable", "Sulafat": "warm",
}


def _gemini_persona():
    """{"voice", "style"}: the persona picks a Gemini voice and how it speaks, once (MongoDB kv "ai_voice:gemini")."""
    if "gemini" in _chosen:
        return _chosen["gemini"]
    from HELPERS import state_store
    stored = state_store.kv_get("ai_voice:gemini") if state_store.enabled() else None
    if isinstance(stored, dict) and stored.get("voice") in GEMINI_VOICES:
        _chosen["gemini"] = stored
        return stored
    choice = {"voice": _cfg("TTS_GEMINI_VOICE", "") or "Algenib", "style": ""}
    try:
        import json
        from HELPERS import ai_client, persona_store
        from HELPERS import ai_prompts as P
        voices = "\n".join(f"{name} ({kind})" for name, kind in GEMINI_VOICES.items())
        raw = ai_client.complete(P.PICK_VOICE_SYSTEM.format(character=(persona_store.get_text() or "")[-2500:]),
                                 [{"role": "user", "content": P.PICK_GEMINI_VOICE.format(voices=voices)}],
                                 max_tokens=200)
        found = json.loads(re.search(r"\{.*\}", raw or "", re.DOTALL).group(0))
        if found.get("voice") in GEMINI_VOICES and not _cfg("TTS_GEMINI_VOICE", ""):
            choice["voice"] = found["voice"]
        choice["style"] = str(found.get("style") or "")[:200]
        logger.info(f"[VOICE] persona picked Gemini voice {choice}")
        if state_store.enabled():
            state_store.kv_set("ai_voice:gemini", choice)
    except Exception as e:
        logger.info(f"[VOICE] could not pick a Gemini voice: {e}")
    _chosen["gemini"] = choice
    return choice


def _speak_gemini(text, out_path, voice=""):
    """Gemini speech: natural, follows a way of speaking ("lazily, with a smirk"); WAV -> mp3."""
    import base64
    import requests
    persona = _gemini_persona()
    style = persona.get("style") or ""
    prompt = f"{style}:\n{text}" if style else text
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {
                "prebuiltVoiceConfig": {"voiceName": voice if voice in GEMINI_VOICES else persona["voice"]}}}}}
    last = ""
    for model in [m.strip() for m in str(_cfg("TTS_GEMINI_MODEL", "gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts")).split(",") if m.strip()]:
        response = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 headers={"x-goog-api-key": gemini_key()}, json=body, timeout=90)
        data = response.json()
        if "error" in data:
            last = f"{model}: {data['error'].get('message', '')[:150]}"
            continue
        part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
        audio = base64.b64decode(part["data"])
        wav = out_path + ".wav"
        if audio[:4] == b"RIFF":
            with open(wav, "wb") as f:
                f.write(audio)
        else:  # raw 16-bit PCM, 24 kHz mono
            import wave
            with wave.open(wav, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(audio)
        ok = _run_ffmpeg(["-i", wav, "-b:a", "64k", out_path])
        os.remove(wav)
        if ok:
            return
        last = f"{model}: ffmpeg failed"
    raise RuntimeError(last or "no Gemini TTS model")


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


_VOICE_RE = re.compile(r"^[a-z]{2,3}-[A-Z]{2}-\w+Neural$")
_chosen = {}  # language -> {"voice", "rate", "pitch"} the persona picked for itself


def _persona_voice(language: str) -> dict:
    """
    Without TTS_VOICE the persona picks its own voice once per language: the model reads its character and
    the edge-tts voices that can speak the language (multilingual ones included) and chooses a voice, speed
    and pitch. Kept in MongoDB (kv "ai_voice:<language>"), so it is chosen once.
    """
    if language in _chosen:
        return _chosen[language]
    from HELPERS import state_store
    stored = state_store.kv_get(f"ai_voice:{language}") if state_store.enabled() else None
    if isinstance(stored, dict) and _VOICE_RE.match(str(stored.get("voice", ""))):
        _chosen[language] = stored
        return stored
    choice = {}
    try:
        import json
        import edge_tts
        from HELPERS import ai_client, persona_store
        from HELPERS import ai_prompts as P
        voices = asyncio.run(edge_tts.list_voices())
        fitting = [v for v in voices if v.get("Locale", "").lower().startswith(language + "-")
                   or "Multilingual" in v.get("ShortName", "")]
        lines = "\n".join(f"{v['ShortName']} ({v.get('Gender', '')}; "
                          f"{', '.join(v.get('VoiceTag', {}).get('VoicePersonalities', []) or [])})" for v in fitting[:60])
        raw = ai_client.complete(P.PICK_VOICE_SYSTEM.format(character=(persona_store.get_text() or "")[-2500:]),
                                 [{"role": "user", "content": P.PICK_VOICE.format(language=language, voices=lines)}],
                                 max_tokens=200)
        found = json.loads(re.search(r"\{.*\}", raw or "", re.DOTALL).group(0))
        names = {v["ShortName"] for v in fitting}
        if found.get("voice") in names:
            rate = found.get("rate", "+0%") if re.match(r"^[+-]\d{1,2}%$", str(found.get("rate", ""))) else "+0%"
            pitch = found.get("pitch", "+0Hz") if re.match(r"^[+-]\d{1,2}Hz$", str(found.get("pitch", ""))) else "+0Hz"
            choice = {"voice": found["voice"], "rate": rate, "pitch": pitch}
            logger.info(f"[VOICE] persona picked {choice} for {language}")
            if state_store.enabled():
                state_store.kv_set(f"ai_voice:{language}", choice)
    except Exception as e:
        logger.info(f"[VOICE] could not pick a voice for {language}: {e}")
    _chosen[language] = choice
    return choice


def _edge_settings(text: str, voice: str = ""):
    """(voice, rate, pitch): an explicit voice, TTS_VOICE, the persona's own pick, or a default for the language."""
    rate, pitch = _cfg("TTS_RATE", "+0%"), _cfg("TTS_PITCH", "+0Hz")
    voice = voice or _cfg("TTS_VOICE", "")
    if voice and _VOICE_RE.match(voice):
        return voice, rate, pitch
    language = text_language(text)
    own = _persona_voice(language)
    if own:
        return own["voice"], own.get("rate", rate), own.get("pitch", pitch)
    return _EDGE_VOICES.get(language, "en-US-GuyNeural"), rate, pitch


def _edge_voice(text: str, voice: str = "") -> str:
    return _edge_settings(text, voice)[0]


def _speak_edge(text, out_path, voice=""):
    import edge_tts
    name, rate, pitch = _edge_settings(text, voice)

    async def _run():
        communicate = edge_tts.Communicate(text, name, rate=rate, pitch=pitch)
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
    backends = ((_speak_gemini, _gemini_available()), (_speak_edge, _edge_available()), (_speak_api, _api_available()))
    for backend, available in backends:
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
