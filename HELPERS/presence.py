"""
"Online" for a bot: Telegram shows no last-seen for bots, so the status goes at the start of the bot's
short description (the "About" text on its profile).

  🟢 online       the main instance runs
  🟡 online       the standby (cloud) instance took over
  😴 resting      stopped on purpose

A crash or a power cut cannot write anything; with failover the standby takes over within a minute
and puts its own status. BOT_STATUS=off leaves the description alone. The texts follow DEFAULT_LANGUAGE
and can be set with BOT_STATUS_ONLINE / BOT_STATUS_RESTING.
"""
import os
import re

from HELPERS.logger import logger

_TEXTS = {
    "uk": ("На зв'язку", "Відпочиває"),
    "ru": ("На связи", "Отдыхает"),
    "en": ("Online", "Resting"),
}
_MARKS = ("🟢", "🟡", "😴", "🔴")
# a status written before: the mark and its words, up to the separator or the end (also several in a row)
_PREFIX = re.compile(r"^(?:\s*(?:" + "|".join(_MARKS) + r")[^·|\n]*(?:[·|]|$)\s*)+")


def enabled() -> bool:
    return str(os.environ.get("BOT_STATUS", "on")).strip().lower() not in ("0", "off", "no", "false")


def _texts():
    lang = (os.environ.get("DEFAULT_LANGUAGE") or "en").strip().lower()[:2]
    if lang == "ua":
        lang = "uk"
    online, resting = _TEXTS.get(lang, _TEXTS["en"])
    return os.environ.get("BOT_STATUS_ONLINE") or online, os.environ.get("BOT_STATUS_RESTING") or resting


def clear(app):
    """Take the status off the description (BOT_STATUS turned off)."""
    try:
        from pyrogram.raw import functions
        info = app.invoke(functions.bots.GetBotInfo(lang_code=""))
        about = _PREFIX.sub("", getattr(info, "about", "") or "").strip()
        app.invoke(functions.bots.SetBotInfo(lang_code="", about=about))
    except Exception as e:
        logger.debug(f"[STATUS] not cleared: {e}")


def _set(app, status: str):
    if not enabled():
        return
    try:
        from pyrogram.raw import functions
        info = app.invoke(functions.bots.GetBotInfo(lang_code=""))
        about = _PREFIX.sub("", getattr(info, "about", "") or "")
        line = f"{status} · {about}" if about else status
        app.invoke(functions.bots.SetBotInfo(lang_code="", about=line[:120]))
        logger.info(f"[STATUS] {status}")
    except Exception as e:
        logger.info(f"[STATUS] not set: {e}")


def online(app, standby: bool = False):
    _set(app, ("🟡 " if standby else "🟢 ") + _texts()[0])


def resting(app):
    _set(app, "😴 " + _texts()[1])
