"""
The bot speaks: text -> voice message, or a round video message ("circle").

Speech engines; TTS_PROVIDER picks the first one to try (auto | gemini | edge | openai | qwen), the rest are fallbacks:
- gemini: Google's speech models (GEMINI_API_KEY); follows a manner and the mood of each line.
- edge: edge-tts (pip package, free, no key; neural voices for most languages).
- openai: any OpenAI-compatible /audio/speech API: TTS_BASE_URL, TTS_API_KEY, TTS_MODEL, TTS_VOICE
  (OpenAI tts-1 / gpt-4o-mini-tts, a local server, ...).
- qwen: Qwen3-TTS through its public Hugging Face Space, no key (TTS_QWEN_SPACE, TTS_QWEN_SPEAKER, HF_TOKEN);
  only when chosen, as the Space is shared and has no Ukrainian.
auto = gemini when a key is set, else edge, else openai.

A line may carry a mood ([[voice angry | text]]) and inline cues ([laughs], [shouting], [whispers], [pause]);
engines that cannot act them out get the plain words.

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
import time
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
    from HELPERS import lazy_pip
    return lazy_pip.present("edge_tts") or lazy_pip.enabled()  # installed on the first voice reply


def _edge_import():
    from HELPERS.lazy_pip import need
    need("edge_tts")
    import edge_tts
    return edge_tts


def _api_available() -> bool:
    return bool(_cfg("TTS_BASE_URL") and _cfg("TTS_MODEL"))


def gemini_key() -> str:
    """GEMINI_API_KEY (or AI_VISION_API_KEY when the vision service is Google's)."""
    key = _cfg("GEMINI_API_KEY", "")
    if not key and "googleapis.com" in str(_cfg("AI_VISION_BASE_URL", "") or "googleapis.com"):
        key = _cfg("AI_VISION_API_KEY", "")
    return key or ""


def _gemini_available() -> bool:
    return bool(gemini_key())


def _provider() -> str:
    """TTS_PROVIDER: auto (Gemini when a key is set, else edge-tts, else the API) or gemini / edge / openai / qwen."""
    value = str(_cfg("TTS_PROVIDER", "auto") or "auto").lower().strip()
    return {"api": "openai", "edge-tts": "edge", "google": "gemini"}.get(value, value)


def enabled() -> bool:
    if str(_cfg("AI_VOICE", "on") or "on").strip().lower() in ("0", "off", "no", "false"):
        return False  # the owner turned voice replies off (/setup or AI_VOICE=off)
    return bool(_ffmpeg()) and (_gemini_available() or _edge_available() or _api_available())


# Gemini's prebuilt voices with their character, for the persona to choose from
GEMINI_VOICES = {
    "Zephyr": "female, bright", "Puck": "male, upbeat", "Charon": "male, informative", "Kore": "female, firm",
    "Fenrir": "male, excitable", "Leda": "female, youthful", "Orus": "male, firm", "Aoede": "female, breezy",
    "Callirrhoe": "female, easy-going", "Autonoe": "female, bright", "Enceladus": "male, breathy",
    "Iapetus": "male, clear", "Umbriel": "male, easy-going", "Algieba": "male, smooth", "Despina": "female, smooth",
    "Erinome": "female, clear", "Algenib": "male, gravelly", "Rasalgethi": "male, informative",
    "Laomedeia": "female, upbeat", "Achernar": "female, soft", "Alnilam": "male, firm", "Schedar": "male, even",
    "Gacrux": "female, mature", "Pulcherrima": "female, forward", "Achird": "male, friendly",
    "Zubenelgenubi": "male, casual", "Vindemiatrix": "female, gentle", "Sadachbia": "female, lively",
    "Sadaltager": "male, knowledgeable", "Sulafat": "female, warm",
}


_CUE_RE = re.compile(r"\[[^\[\]\n]{1,30}\]")  # inline cues: [laughs] [shouting] [whispers] [pause]


def split_mood(arg: str):
    """[[voice angry | text]] -> ("angry", "text"); no mood -> ("", text). A mood is a few words before '|'."""
    arg = (arg or "").strip()
    head, sep, rest = arg.partition("|")
    if sep and rest.strip() and 0 < len(head.strip()) <= 40 and len(head.split()) <= 5:
        return head.strip(), rest.strip()
    return "", arg


# Sound effects on the voice, picked by the persona inside the mood: [[voice radio, tired | text]].
# Plain ffmpeg filters, a few milliseconds of CPU. Each: (filter on the voice, extra sounds or None).
_SR = "aformat=sample_rates=24000:channel_layouts=mono"
_LOUD = "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=24000"  # effects cut loudness: bring it back to the plain voice
EFFECTS = {
    # walkie-talkie: narrow band, squashed and a bit crunchy, a burst of static before and a "roger" beep after
    "radio": ("highpass=f=700,lowpass=f=2600,equalizer=f=1500:t=q:w=1:g=8,volume=9,"
              "asoftclip=type=hard:threshold=0.45,acrusher=bits=5:mode=log:mix=0.35,"
              "highpass=f=600,lowpass=f=2800", "radio"),
    "phone": ("highpass=f=300,lowpass=f=3400,acompressor=threshold=-20dB:ratio=4,acrusher=bits=10:mix=0.1", None),
    # megaphone: a horn's honky midrange, driven into hard clipping, with a short metallic ring
    "megaphone": ("highpass=f=600,lowpass=f=4500,equalizer=f=1700:t=q:w=1.2:g=10,volume=6,"
                  "asoftclip=type=hard:threshold=0.6,aecho=0.9:0.5:9|17:0.35|0.2,"
                  "aecho=1.0:0.8:140|290:0.2|0.08,highpass=f=500", None),  # + a faint slap back, like outdoors
    "robot": ("afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75", None),
    # echo: quieter, softer repeats that fade, so the voice itself stays on top
    "echo": ("aecho=1.0:0.9:220|440|660:0.22|0.11|0.05,lowpass=f=7000", None),
    "underwater": ("lowpass=f=450,vibrato=f=3:d=0.25,aecho=0.6:0.5:40:0.5,volume=1.6", None),
    "helium": ("asetrate=24000*1.45,aresample=24000,atempo=0.69", None),
    "demon": ("asetrate=24000*0.72,aresample=24000,atempo=1.39,aecho=0.8:0.7:50:0.3", None),
}
_EFFECT_WORDS = {
    "radio": ("radio", "walkie", "talkie", "рац", "радио", "радіо"),
    "phone": ("phone", "телефон"),
    "megaphone": ("megaphone", "мегафон", "рупор", "loudspeaker"),
    "robot": ("robot", "робот"),
    "echo": ("echo", "cave", "эхо", "луна", "печер", "пещер"),
    "underwater": ("underwater", "под вод", "під вод"),
    "helium": ("helium", "chipmunk", "гелий", "гелій", "бурундук"),
    "demon": ("demon", "monster", "демон", "монстр"),
}


def split_effect(mood: str):
    """"radio, tired" -> ("radio", "tired"): a sound effect named among the mood words, and the rest."""
    low = (mood or "").lower()
    for name, words in _EFFECT_WORDS.items():
        for w in words:
            if w in low:
                rest = re.sub(r"[\w-]*" + re.escape(w) + r"[\w-]*", "", mood, count=1, flags=re.I)
                return name, re.sub(r"^[\s,;]+|[\s,;]+$", "", re.sub(r"\s*,\s*,", ",", rest))
    return "", mood


def apply_effect(src: str, effect: str, out_path: str) -> str:
    """The voice through an effect (see EFFECTS); returns the new file, or `src` when it fails."""
    if effect not in EFFECTS or not _ffmpeg():
        return src
    voice_filter, extra = EFFECTS[effect]
    if extra == "radio":
        graph = (f"[0:a]{_SR},{voice_filter},{_SR}[dry];"
                 # a steady hiss under the voice while the button is held
                 f"anoisesrc=c=pink:a=0.04,highpass=f=800,lowpass=f=3000,{_SR}[hiss];"
                 f"[dry][hiss]amix=inputs=2:duration=first:normalize=0[v];"
                 f"anoisesrc=d=0.22:c=white:a=0.35,highpass=f=900,lowpass=f=3500,{_SR},afade=t=out:st=0.12:d=0.1[n];"
                 f"sine=f=1250:d=0.09,volume=0.35,{_SR}[b1];sine=f=950:d=0.09,volume=0.35,{_SR}[b2];"
                 f"anoisesrc=d=0.12:c=white:a=0.25,highpass=f=900,lowpass=f=3500,{_SR}[n2];"
                 f"[n][v][b1][b2][n2]concat=n=5:v=0:a=1,{_LOUD}[out]")
        args = ["-i", src, "-filter_complex", graph, "-map", "[out]", "-b:a", "64k", out_path]
    else:
        args = ["-i", src, "-af", f"{_SR},{voice_filter},{_LOUD}", "-b:a", "64k", out_path]
    if _run_ffmpeg(args, timeout=60) and os.path.isfile(out_path) and os.path.getsize(out_path) > 0:
        return out_path
    return src


def plain(text: str) -> str:
    """The words without the inline cues, for history and for engines that would read the cues aloud."""
    return re.sub(r"\s{2,}", " ", _CUE_RE.sub(" ", text or "")).strip()


# rough edge-tts mapping of a mood: (rate %, pitch Hz) added to the voice's own
_MOOD_SHIFT = (
    (r"angr|furious|shout|yell|excit|hyped|energ|rage|loud|panic|scream|зл|крич|ор", (12, 6)),
    (r"happy|cheer|joy|laugh|playful|smirk|весел|радіс|рад", (6, 3)),
    (r"sad|tired|lazy|bored|sleepy|gloom|сум|втом|лін|нудь", (-12, -4)),
    (r"whisper|quiet|soft|secret|шеп|тих", (-6, -2)),
)


def _shift(value: str, delta: int, unit: str) -> str:
    match = re.match(r"^([+-]?\d+)", str(value or "0"))
    number = max(-50, min(50, (int(match.group(1)) if match else 0) + delta))
    return f"{number:+d}{unit}"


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


_LANGUAGE_NAMES = {"uk": "Ukrainian", "ru": "Russian", "en": "English", "de": "German", "pl": "Polish",
                   "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese", "tr": "Turkish",
                   "ar": "Arabic", "hi": "Hindi", "ja": "Japanese", "zh": "Chinese", "ko": "Korean"}


def _gemini_prompt(text: str, style: str, mood: str) -> str:
    """
    Director's notes, then the transcript. A plain "manner: text" prompt makes the model read the manner
    aloud before the line; with these headings it speaks only the transcript.
    """
    manner = ", ".join(x.strip().rstrip(".") for x in (mood, style) if x and x.strip())
    notes = [f"Language: {_LANGUAGE_NAMES.get(text_language(plain(text)), 'the language of the transcript')}"]
    if manner:
        notes.append(f"Style: {manner}")
    notes.append("Bracketed cues like [laughs] or [shouting] are acted out, never read aloud.")
    return "### DIRECTOR'S NOTES\n" + "\n".join(notes) + "\n\n### TRANSCRIPT\n" + text


def _speak_gemini(text, out_path, voice="", mood="", timeout=None):
    """Gemini speech: natural, follows a way of speaking ("lazily, with a smirk") and the mood of the line."""
    import base64
    import requests
    persona = _gemini_persona()
    prompt = _gemini_prompt(text, persona.get("style") or "", mood)
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {
                "prebuiltVoiceConfig": {"voiceName": voice if voice in GEMINI_VOICES else persona["voice"]}}}}}
    last = ""
    for model in [m.strip() for m in str(_cfg("TTS_GEMINI_MODEL", "gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts")).split(",") if m.strip()]:
        response = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 headers={"x-goog-api-key": gemini_key()}, json=body,
                                 timeout=timeout or float(_cfg("TTS_GEMINI_TIMEOUT", 25) or 25))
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


READ_STYLE = ("reading a text aloud to friends: expressive and alive, with emotions that follow the meaning, "
              "natural intonation and correct word stress, short pauses between items")


def _split_for_speech(text: str, size: int = 900) -> list:
    """Pieces of at most `size` characters, cut at paragraphs, then sentences, then spaces."""
    units = []  # (separator before it, text)
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(para.split())
        if not para:
            continue
        sentences = [para] if len(para) <= size else re.split(r"(?<=[.!?…»])\s+", para)
        for i, sentence in enumerate(sentences):
            while len(sentence) > size:  # an endless sentence: cut at a space
                cut = sentence.rfind(" ", 0, size)
                cut = cut if cut > 0 else size
                units.append(("\n\n" if i == 0 else " ", sentence[:cut]))
                sentence, i = sentence[cut:].strip(), 1
            units.append(("\n\n" if i == 0 else " ", sentence))
    pieces, current = [], ""
    for sep, unit in units:
        if current and len(current) + len(sep) + len(unit) > size:
            pieces.append(current)
            current = unit
        else:
            current = current + sep + unit if current else unit
    if current:
        pieces.append(current)
    return pieces


def _speak_gemini_long(text, out_path, voice="", mood=""):
    """A long text with Google's voice: read in pieces at once (a few in parallel), then glued in order."""
    from concurrent.futures import ThreadPoolExecutor
    pieces = _split_for_speech(text)
    folder = os.path.dirname(out_path)
    style = ", ".join(x for x in (mood, READ_STYLE) if x)
    voice = voice or _gemini_persona().get("voice", "")

    def one(item):
        index, piece = item
        path = os.path.join(folder, f"part{index:03d}.mp3")
        for attempt in range(3):  # a busy free tier answers "try again" now and then
            try:
                _speak_gemini(piece, path, voice, style, timeout=90)
                return path
            except Exception as e:
                if attempt == 2:
                    raise
                logger.info(f"[VOICE] piece {index} again: {str(e)[:100]}")
                time.sleep(3 * (attempt + 1))

    with ThreadPoolExecutor(max_workers=int(_cfg("TTS_GEMINI_PARALLEL", 3) or 3)) as pool:
        paths = list(pool.map(one, enumerate(pieces)))
    listing = os.path.join(folder, "parts.txt")
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(p)}'\n" for p in paths)
    if not _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out_path]):
        raise RuntimeError("could not glue the pieces")
    logger.info(f"[VOICE] long text: {len(pieces)} pieces with Google's voice")


QWEN_SPEAKERS = {"Aiden": "male", "Dylan": "male", "Eric": "male", "Ryan": "male", "Uncle_fu": "male, older",
                 "Ono_anna": "female", "Serena": "female", "Sohee": "female", "Vivian": "female"}
_QWEN_LANGUAGES = {"zh": "Chinese", "en": "English", "ja": "Japanese", "ko": "Korean", "fr": "French",
                   "de": "German", "es": "Spanish", "pt": "Portuguese", "ru": "Russian"}


def _qwen_available() -> bool:
    return bool(_cfg("TTS_QWEN_SPACE", "https://qwen-qwen3-tts.hf.space"))


def _speak_qwen(text, out_path, voice="", mood=""):
    """
    Qwen3-TTS through its public Hugging Face Space (no key; HF_TOKEN raises the free GPU quota).
    A fixed speaker plus an instruction for the mood. No Ukrainian among its languages.
    """
    import json
    import requests
    base = str(_cfg("TTS_QWEN_SPACE", "https://qwen-qwen3-tts.hf.space")).rstrip("/") + "/gradio_api"
    headers = {"Authorization": f"Bearer {_cfg('HF_TOKEN')}"} if _cfg("HF_TOKEN") else {}
    speaker = voice if voice in QWEN_SPEAKERS else _cfg("TTS_QWEN_SPEAKER", "Ryan")
    words = plain(text)
    instruct = ", ".join(x for x in (mood, _gemini_persona().get("style") if gemini_key() else "") if x)
    data = [words, _QWEN_LANGUAGES.get(text_language(words), "Auto"), speaker, instruct, "1.7B"]
    event = requests.post(f"{base}/call/generate_custom_voice", json={"data": data}, headers=headers, timeout=30).json()
    url = ""
    with requests.get(f"{base}/call/generate_custom_voice/{event['event_id']}", headers=headers,
                      stream=True, timeout=180) as stream:
        kind = ""
        for line in stream.iter_lines(decode_unicode=True):
            if line.startswith("event:"):
                kind = line[6:].strip()
            elif line.startswith("data:") and kind in ("complete", "error"):
                payload = json.loads(line[5:].strip() or "null")
                if kind == "error" or not payload:
                    raise RuntimeError(f"qwen space: {payload}")
                url = (payload[0] or {}).get("url", "")
                break
    if not url:
        raise RuntimeError("qwen space returned no audio")
    wav = out_path + ".wav"
    with open(wav, "wb") as f:
        f.write(requests.get(url, headers=headers, timeout=60).content)
    ok = _run_ffmpeg(["-i", wav, "-b:a", "64k", out_path])
    os.remove(wav)
    if not ok:
        raise RuntimeError("ffmpeg failed")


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
        edge_tts = _edge_import()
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


def _speak_edge(text, out_path, voice="", mood=""):
    edge_tts = _edge_import()
    text = plain(text)
    name, rate, pitch = _edge_settings(text, voice)
    for pattern, (dr, dp) in _MOOD_SHIFT:
        if mood and re.search(pattern, mood, re.IGNORECASE):
            rate, pitch = _shift(rate, dr, "%"), _shift(pitch, dp, "Hz")
            break

    async def _run():
        communicate = edge_tts.Communicate(text, name, rate=rate, pitch=pitch)
        await communicate.save(out_path)
    asyncio.run(_run())


def _speak_api(text, out_path, voice="", mood=""):
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    from openai import OpenAI
    client = OpenAI(base_url=_cfg("TTS_BASE_URL"), api_key=_cfg("TTS_API_KEY", "none"), timeout=120.0, max_retries=1)
    extra = {}
    if mood and "gpt-4o" in str(_cfg("TTS_MODEL")):  # only these models take a manner
        extra["instructions"] = f"Speak {mood}."
    response = client.audio.speech.create(model=_cfg("TTS_MODEL"), voice=voice or _cfg("TTS_VOICE", "alloy"),
                                          input=plain(text), response_format="mp3", **extra)
    response.write_to_file(out_path)


def _backends():
    """Speech engines in the order to try: TTS_PROVIDER first, the others as fallbacks."""
    engines = {"gemini": (_speak_gemini, _gemini_available()), "edge": (_speak_edge, _edge_available()),
               "openai": (_speak_api, _api_available()), "qwen": (_speak_qwen, _qwen_available())}
    first = _provider()
    order = [first] if first in engines else []
    order += [n for n in ("gemini", "edge", "openai") if n not in order]
    return [engines[n] for n in order]


LONG_TEXT = 1200  # characters: longer texts go to edge-tts first (Gemini's speech times out on them)


def synthesize(text: str, folder: str, voice: str = "", name: str = "speech", mood: str = "",
               max_chars: int = 4000) -> str:
    """Text -> mp3 in `folder`; returns the path or '' (logged). `mood`: how to say this line ("angry")."""
    text = (text or "").strip()[:max_chars]
    if not plain(text):
        return ""
    out = os.path.join(folder, name + ".mp3")
    errors = []
    backends = _backends()
    if len(text) > LONG_TEXT:
        # a long text read aloud: Google's voice in pieces (emotions, stress, the persona's voice), glued
        # together; edge-tts (any length, plainer) only if that fails
        backends = [(_speak_gemini_long, _gemini_available()), (_speak_edge, _edge_available())] + \
                   [b for b in backends if b[0] not in (_speak_edge, _speak_gemini)]
    for backend, available in backends:
        if not available:
            continue
        try:
            backend(text, out, voice, mood)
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


def send_spoken(app, chat_id, text, kind="voice", reply_to=None, thread_id=None, voice="", audio_path="",
                mood="", max_chars: int = 4000) -> bool:
    """Say `text` (or send `audio_path`) as a voice message or a circle. True when sent."""
    from pyrogram import enums
    from pyrogram.types import ReplyParameters
    if not _ffmpeg():
        logger.warning("[VOICE] ffmpeg not found")
        return False
    folder = tempfile.mkdtemp(prefix="say_")
    try:
        action = enums.ChatAction.RECORD_VIDEO_NOTE if kind == "circle" else enums.ChatAction.RECORD_AUDIO
        # Telegram shows "recording..." for about 5 s: repeat it until the message is sent
        stop = threading.Event()

        def _keep_recording():
            while not stop.is_set():
                try:
                    app.send_chat_action(chat_id, action, **({"message_thread_id": thread_id} if thread_id else {}))
                except Exception:
                    pass
                stop.wait(4)
        threading.Thread(target=_keep_recording, daemon=True).start()
        effect, mood = split_effect(mood)
        source = audio_path or synthesize(text, folder, voice, mood=mood, max_chars=max_chars)
        if not source:
            return False
        if effect:
            source = apply_effect(source, effect, os.path.join(folder, "fx.mp3"))
            logger.info(f"[VOICE] {chat_id} effect {effect}")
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
        try:
            stop.set()
        except NameError:
            pass
        shutil.rmtree(folder, ignore_errors=True)
