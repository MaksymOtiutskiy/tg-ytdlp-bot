"""
NSFW by what is actually in the video, not by words: the video goes out blurred (#nsfw, a spoiler)
when the platform itself marked it adult, or when a vision model sees nudity in its frames.

  - platform marks (no cost): yt-dlp's age_limit >= 18 (YouTube age gate, Reddit "over 18",
    X "sensitive media" and other extractors that report it)
  - frames (one picture per video): the same contact sheet the persona watches, one yes/no question.
    On by default only when pictures have their own key (GEMINI_API_KEY / AI_VISION_API_KEY), so it does
    not eat the chat model's tokens; NSFW_AI=on forces it, NSFW_AI=off turns it off.

Results are cached per file hash of the link, so a re-sent video is not checked twice.
"""
import os
import shutil
import tempfile

from HELPERS.logger import logger


def _setting():
    return str(os.environ.get("NSFW_AI", "auto")).strip().lower()


def platform_flag(info: dict) -> bool:
    if not isinstance(info, dict):
        return False
    try:
        if int(info.get("age_limit") or 0) >= 18:
            return True
    except (TypeError, ValueError):
        pass
    return bool(info.get("over_18") or info.get("possibly_sensitive"))


def frames_enabled() -> bool:
    mode = _setting()
    if mode in ("off", "0", "no", "false"):
        return False
    from HELPERS import ai_client, ai_vision
    if not ai_vision.enabled():
        return False
    return mode in ("on", "1", "yes", "true") or ai_client.vision_separate()


def frames_nude(path: str, duration: float = 0, key: str = "") -> bool:
    """Does any frame show nudity or sex? One contact sheet, one short answer; cached by `key`."""
    from HELPERS import ai_client, ai_vision
    from HELPERS import ai_prompts as P
    if key:
        known = ai_vision.cached("nsfw:" + key)
        if known:
            return known == "yes"
    folder = tempfile.mkdtemp(prefix="nsfw-")
    try:
        sheet = ai_vision.contact_sheet(path, folder, duration)
        if not sheet:
            return False
        with open(sheet, "rb") as f:
            answer = (ai_client.see(P.NSFW_CHECK, f.read(), max_tokens=5) or "").strip().lower()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    nude = answer.startswith("yes") or answer.startswith("так") or answer.startswith("да")
    if answer and key:
        ai_vision._store("nsfw:" + key, "nsfw", "yes" if nude else "no")
    return nude


def check(path: str, info: dict = None, url: str = "", frames: bool = True) -> bool:
    """True when the video should be blurred. The platform mark is free and decides alone; frames=False
    (no blur would be applied anyway) skips the paid look at the frames."""
    if platform_flag(info or {}):
        logger.info(f"[NSFW] {url[:80]} marked adult by the platform")
        return True
    if not frames or not path or not os.path.isfile(path) or not frames_enabled():
        return False
    try:
        key = ""
        if isinstance(info, dict) and info.get("id"):
            key = f"{info.get('extractor_key', '')}:{info['id']}"
        nude = frames_nude(path, (info or {}).get("duration") or 0, key)
        if nude:
            logger.info(f"[NSFW] {url[:80]} nudity in the frames")
        return nude
    except Exception as e:
        logger.info(f"[NSFW] frame check failed: {e}")
        return False
