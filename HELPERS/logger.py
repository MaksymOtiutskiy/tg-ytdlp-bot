# ############################################################################################
import logging
import time
import threading
try:
    from sdnotify import SystemdNotifier
    SDNOTIFY_AVAILABLE = True
except ImportError:
    SDNOTIFY_AVAILABLE = False
    SystemdNotifier = None
from pyrogram import enums
import re
from CONFIG.config import Config
from HELPERS.safe_messeger import safe_send_message
from services.stats_events import capture_message_context

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot.log', mode='a', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

def close_logger():
    """Close all logging handlers to prevent file descriptor leaks"""
    try:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
        logger.info("Logger handlers closed successfully")
    except Exception as e:
        logger.error(f"Error closing logger handlers: {e}")

# WatchDog
if SDNOTIFY_AVAILABLE:
    notifier = SystemdNotifier()
    
    def watchdog_loop():
        while True:
            notifier.notify("WATCHDOG=1")
            logger.info("[Watchdog] Sent WATCHDOG=1")
            time.sleep(30)  # Frequency is less than WatchdogSec

    # Start watchdog thread
    threading.Thread(target=watchdog_loop, daemon=True).start()

    # At the beginning of initialization
    notifier.notify("READY=1")
    logger.info("[Watchdog] Sent READY=1")
else:
    logger.info("[Watchdog] SystemdNotifier not available - watchdog disabled")
# Utility: pick proper log channel per kind

def get_log_channel(kind: str = "general", nsfw: bool = False, paid: bool = False) -> int:
    """Returns the appropriate Telegram chat ID for logs.

    kind: "general" | "video" | "image"
    nsfw: if True and kind is media, route to NSFW channel
    paid: if True, route to paid media channel
    """
    try:
        kind_normalized = (kind or "general").strip().lower()
        if paid:
            # For paid media never fallback to general LOGS_ID
            return getattr(Config, "LOGS_PAID_ID", 0) or getattr(Config, "LOG_EXCEPTION", 0)
        if nsfw and kind_normalized in ("video", "image"):
            # For NSFW media never fallback to general LOGS_ID
            return getattr(Config, "LOGS_NSFW_ID", 0) or getattr(Config, "LOG_EXCEPTION", 0)
        if kind_normalized == "video":
            # For video never fallback to general LOGS_ID
            return getattr(Config, "LOGS_VIDEO_ID", 0) or getattr(Config, "LOG_EXCEPTION", 0)
        if kind_normalized == "image":
            # For image never fallback to general LOGS_ID
            return getattr(Config, "LOGS_IMG_ID", 0) or getattr(Config, "LOG_EXCEPTION", 0)
        # General messages and other kinds use LOGS_ID
        return getattr(Config, "LOGS_ID", 0)
    except Exception:
        # In case of unexpected errors avoid misrouting media to LOGS_ID
        if kind in ("video", "image") or nsfw or paid:
            return getattr(Config, "LOG_EXCEPTION", 0)
        return getattr(Config, "LOG_EXCEPTION", getattr(Config, "LOGS_ID", 0))

# Send Message to Logger

def send_to_logger(message, msg):
    capture_message_context(message)
    user_id = message.chat.id
    msg_with_id = f"{message.chat.first_name} - {user_id}\n \n{msg}"
    # Print (user_id, "-", msg)
    safe_send_message(get_log_channel("general"), msg_with_id,
                     parse_mode=enums.ParseMode.HTML)

# Send Message to User Only

def send_to_user(message, msg):
    capture_message_context(message)
    user_id = message.chat.id
    safe_send_message(user_id, msg, parse_mode=enums.ParseMode.HTML, message=message)

# Send Message to All ...

def send_to_all(message, msg, parse_mode=None):
    capture_message_context(message)
    user_id = message.chat.id
    msg_with_id = f"{message.chat.first_name} - {user_id}\n \n{msg}"
    safe_send_message(get_log_channel("general"), msg_with_id, parse_mode=enums.ParseMode.HTML)
    safe_send_message(user_id, msg, parse_mode=parse_mode or enums.ParseMode.HTML, message=message)

# --- Helpers for error logging -------------------------------------------------

def _extract_url_from_message(message) -> str:
    """Best-effort extraction of the first URL from user message text/caption."""
    try:
        text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
        if not text:
            return ""
        match = re.search(r"https?://\S+", text)
        return match.group(0) if match else ""
    except Exception:
        return ""

# Send Error Message to User and LOG_EXCEPTION channel
def send_error_to_user(message, msg, url: str = None):
    capture_message_context(message)
    """Send error message to user and log it to LOG_EXCEPTION channel.

    url: optional explicit URL that caused the error; if not provided, will be
         extracted from the user's message text/caption when possible.
    """
    user_id = message.chat.id
    url_str = (url or _extract_url_from_message(message) or "").strip()
    if url_str:
        msg_with_id = f"{message.chat.first_name} - {user_id}\n \nURL: {url_str}\n\n{msg}"
    else:
        msg_with_id = f"{message.chat.first_name} - {user_id}\n \n{msg}"
    # Send to LOG_EXCEPTION channel for error tracking
    safe_send_message(Config.LOG_EXCEPTION, msg_with_id, parse_mode=enums.ParseMode.HTML)
    # Groups, and the download report with cookie instructions in private chats, get a human reply;
    # the technical text goes to the console and the log channel only
    is_group = isinstance(user_id, int) and user_id < 0
    if is_group or "Error Code:" in str(msg):
        plain = re.sub(r"<[^>]+>", "", str(msg))
        logger.error(f"[USER-ERROR] chat {user_id} url={url_str or '-'}: {plain[-1500:]}")
        # the AI agent tries other ways first (HELPERS/agent.py); it replies itself when done
        if "Error Code:" in str(msg) and error_kind(msg)[0] in ("login", "other"):
            try:
                from HELPERS import agent
                if agent.start_failure(message, url_str, plain, user_error_text(user_id, msg, url_str, use_ai=False)):
                    safe_send_message(user_id, "🔧 Стандартно не вийшло, пробую інакше…", message=message)
                    return
            except Exception as e:
                logger.warning(f"[AGENT] not started: {e}")
        text = user_error_text(user_id, msg, url_str)
        if text:
            safe_send_message(user_id, text, message=message)
        return
    # Send to user
    safe_send_message(user_id, msg, parse_mode=enums.ParseMode.HTML, message=message)


# (kind, needles in the error, reason for the AI). Checked in order on the error part of the report.
_ERROR_KINDS = (
    ("unsupported", ("Unsupported URL", "UNSUPPORTED_URL"), None),  # a link that is not a video: stay silent
    ("private", ("Private video", "PRIVATE_VIDEO", "This account is private"),
     "відео приватне, його бачать тільки автор і його друзі"),
    ("removed", ("Video unavailable", "has been removed", "VIDEO_UNAVAILABLE", "HTTP Error 404", "not available in your country"),
     "відео видалене, заблоковане або недоступне в цій країні"),
    ("login", ("Sign in to confirm", "not a bot", "SIGN_IN_REQUIRED", "login required", "log in", "HTTP Error 401",
               "HTTP_401", "HTTP Error 403", "HTTP_403", "requires authentication", "rate-limit", "cookies", "confirm your age", "age-restricted", "inappropriate"),
     "сайт зараз не віддає це відео боту без входу в акаунт (часто минає за годину-дві)"),
)

_PHRASES = {
    "private": {"uk": ["🔒 Відео закрите, його бачать тільки автор і друзі. Відкриють, і я скачаю."],
                "ru": ["🔒 Видео закрыто, его видят только автор и друзья. Откроют, и я скачаю."],
                "en": ["🔒 That video is private. If it goes public, I'll grab it."]},
    "removed": {"uk": ["🚫 Схоже, відео видалили або заблокували. Є інше посилання? Скачаю."],
                "ru": ["🚫 Похоже, видео удалили или заблокировали. Есть другая ссылка? Скачаю."],
                "en": ["🚫 Looks like the video was removed or blocked. Got another link?"]},
    "login": {"uk": ["😅 Цей ролик сайт мені зараз не віддає. Спробуйте за годинку, а інші посилання кидайте, качаю.",
                     "🙈 Тут вперлись і не віддають саме це відео. Не здаюсь: спробую пізніше, решту качаю як завжди.",
                     "😤 Сайт сьогодні жадібний на це відео. Киньте ще раз трохи згодом або інше посилання."],
              "ru": ["😅 Этот ролик сайт мне сейчас не отдаёт. Попробуйте через часок, а остальные ссылки кидайте, качаю.",
                     "🙈 Упёрлись и не отдают именно это видео. Попробую позже, остальное качаю как обычно."],
              "en": ["😅 The site won't hand this one over right now. Try again in an hour; other links work fine."]},
    "other": {"uk": ["⚠️ Це відео не піддалося. Киньте ще раз за хвилину або інше посилання, спробую знову.",
                     "😬 З цим відео щось не склалось. Спробуйте ще раз трохи згодом."],
              "ru": ["⚠️ Это видео не поддалось. Киньте ещё раз через минуту или другую ссылку, попробую снова."],
              "en": ["⚠️ This one didn't work out. Send it again in a minute or try another link."]},
}


def error_kind(msg) -> tuple:
    """(kind, reason) for a download error report; the instructions above the divider are ignored."""
    text = str(msg or "")
    if "Error Code:" in text:
        text = text[text.index("Error Code:"):]
    low = text.lower()
    for kind, needles, reason in _ERROR_KINDS:
        if any(n.lower() in low for n in needles):
            return kind, reason
    return "other", "щось пішло не так при скачуванні"


def user_error_text(chat_id, msg, url: str = "", use_ai: bool = True) -> str:
    """A reply the chat can live with: the persona's own words if the AI is on there, else a ready phrase."""
    import random
    kind, reason = error_kind(msg)
    if kind == "unsupported":
        return ""
    if use_ai:
        try:
            from HELPERS import ai_buddy
            text = ai_buddy.explain_failure(chat_id, reason, url)
            if text:
                return text
        except Exception as e:
            logger.info(f"[USER-ERROR] AI reply failed: {e}")
    try:
        from CONFIG.LANGUAGES.language_router import language_router
        lang = language_router.get_user_language(chat_id) or "uk"
    except Exception:
        lang = "uk"
    lang = {"ua": "uk"}.get(lang, lang)
    phrases = _PHRASES[kind]
    return random.choice(phrases.get(lang) or phrases["en"])


def group_error_text(chat_id, msg) -> str:
    """Kept for older callers."""
    return user_error_text(chat_id, msg)

# Log error message to LOG_EXCEPTION channel (without sending to user)
def log_error_to_channel(message, msg, url: str = None):
    capture_message_context(message)
    """Log error message to LOG_EXCEPTION channel only.

    url: optional explicit URL that caused the error; if not provided, will be
         extracted from the user's message text/caption when possible.
    """
    user_id = message.chat.id
    url_str = (url or _extract_url_from_message(message) or "").strip()
    if url_str:
        msg_with_id = f"{message.chat.first_name} - {user_id}\n \nURL: {url_str}\n\n{msg}"
    else:
        msg_with_id = f"{message.chat.first_name} - {user_id}\n \n{msg}"
    # Send to LOG_EXCEPTION channel for error tracking
    safe_send_message(Config.LOG_EXCEPTION, msg_with_id, parse_mode=enums.ParseMode.HTML)
