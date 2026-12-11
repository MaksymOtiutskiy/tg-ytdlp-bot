# Environment-driven configuration
#
# Used automatically when CONFIG/config.py does not exist (see CONFIG/__init__.py).
# It takes the template from CONFIG/_config.py and overrides values from
# environment variables, so secrets never have to be committed or uploaded
# as files. Handy for Render, Docker, Koyeb, Fly.io and similar hosts.
#
# Main variables:
#   API_ID, API_HASH, BOT_TOKEN          Telegram credentials (required)
#   BOT_NAME                             bot username without @
#   OWNER_ID / ADMIN_IDS                 admin user ids (comma separated)
#   LOG_GROUP                            one chat id for all log channels
#   ALLOWED_GROUP                        group ids the bot serves (comma separated)
#   SUBSCRIBE_CHANNEL, SUBSCRIBE_CHANNEL_URL
#   DEFAULT_LANGUAGE                     en, uk, ru, ... (default: en)
#   LOW_MEMORY=1                         small limits for 512 MB hosts
#   MAX_CONCURRENT_DOWNLOADS             0 = unlimited, 1 = one at a time
#   GROUP_AUTO_DOWNLOAD, GROUP_DEFAULT_FORMAT, GROUP_IGNORE_UNSUPPORTED,
#   GROUP_PROGRESS_INTERVAL
#   PORT, DASHBOARD_USERNAME, DASHBOARD_PASSWORD
#   CFG_<NAME>=<python literal>          override any Config attribute, e.g. CFG_MAX_PLAYLIST_COUNT=20

import ast
import os

from CONFIG._config import Config
from CONFIG.limits import LimitsConfig


def _env(name, default=None):
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def _int(name, default):
    value = _env(name)
    try:
        return int(value) if value is not None else default
    except ValueError:
        return default


def _bool(name, default):
    value = _env(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _ids(name):
    value = _env(name)
    if not value:
        return None
    return [int(x) for x in value.replace(";", ",").split(",") if x.strip()]


def _literal(value):
    try:
        return ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return value


# --- Telegram credentials -------------------------------------------------
Config.API_ID = _int("API_ID", Config.API_ID)
Config.API_HASH = _env("API_HASH", Config.API_HASH)
Config.BOT_TOKEN = _env("BOT_TOKEN", Config.BOT_TOKEN)

_bot_name = _env("BOT_NAME")
if _bot_name:
    _bot_name = _bot_name.lstrip("@")
    Config.BOT_NAME = _bot_name
    Config.BOT_NAME_FOR_USERS = _bot_name
    Config.BOT_DB_PATH = f"bot/{_bot_name}/"
    Config.MINIAPP_URL = f"https://t.me/{_bot_name}/?startapp"

# --- People and chats -----------------------------------------------------
_owner = _int("OWNER_ID", None)
_admins = _ids("ADMIN_IDS") or ([_owner] if _owner else None)
if _admins:
    Config.ADMIN = _admins
    Config.STAR_RECEIVER = _admins[0]

_log = _int("LOG_GROUP", None)
if _log:
    for _key in ("LOGS_ID", "LOGS_VIDEO_ID", "LOGS_NSFW_ID", "LOGS_IMG_ID", "LOGS_PAID_ID", "LOG_EXCEPTION"):
        setattr(Config, _key, _log)

_groups = _ids("ALLOWED_GROUP")
if _groups is not None:
    Config.ALLOWED_GROUP = _groups
elif _log:
    Config.ALLOWED_GROUP = [_log]

_sub = _int("SUBSCRIBE_CHANNEL", None)
if _sub:
    Config.SUBSCRIBE_CHANNEL = _sub
elif _log:
    Config.SUBSCRIBE_CHANNEL = _log
Config.SUBSCRIBE_CHANNEL_URL = _env("SUBSCRIBE_CHANNEL_URL", Config.SUBSCRIBE_CHANNEL_URL)

if _bot_name:
    Config.REQUIRED_CHANNEL_MENTION = _env("REQUIRED_CHANNEL_MENTION", f"@{_bot_name}")
    Config.CREDITS_MANAGED_BY = _env("CREDITS_MANAGED_BY", f"@{_bot_name}")
    Config.CREDITS_BOTS = _env("CREDITS_BOTS", "")

# --- Storage and optional services ----------------------------------------
Config.USE_FIREBASE = _bool("USE_FIREBASE", False)
Config.YOUTUBE_POT_ENABLED = _bool("YOUTUBE_POT_ENABLED", False)
Config.YOUTUBE_POT_BASE_URL = _env("YOUTUBE_POT_BASE_URL", Config.YOUTUBE_POT_BASE_URL)
Config.CHANNEL_GUARD_SESSION_STRING = _env("CHANNEL_GUARD_SESSION_STRING", Config.CHANNEL_GUARD_SESSION_STRING)

# --- Dashboard / HTTP port -------------------------------------------------
Config.DASHBOARD_PORT = _int("PORT", Config.DASHBOARD_PORT)
Config.DASHBOARD_USERNAME = _env("DASHBOARD_USERNAME", Config.DASHBOARD_USERNAME)
Config.DASHBOARD_PASSWORD = _env("DASHBOARD_PASSWORD", Config.DASHBOARD_PASSWORD)

# --- Behaviour --------------------------------------------------------------
Config.DEFAULT_LANGUAGE = _env("DEFAULT_LANGUAGE", getattr(Config, "DEFAULT_LANGUAGE", "en"))
# LOW_MEMORY (set by LIGHT_MODE in docker-entrypoint.sh): one download at a time unless set
Config.MAX_CONCURRENT_DOWNLOADS = _int("MAX_CONCURRENT_DOWNLOADS",
                                       1 if _bool("LOW_MEMORY", False) else getattr(Config, "MAX_CONCURRENT_DOWNLOADS", 0))
Config.GROUP_AUTO_DOWNLOAD = _bool("GROUP_AUTO_DOWNLOAD", getattr(Config, "GROUP_AUTO_DOWNLOAD", True))
Config.GROUP_DEFAULT_FORMAT = _env("GROUP_DEFAULT_FORMAT", getattr(Config, "GROUP_DEFAULT_FORMAT", None))
Config.GROUP_COMPACT_CAPTION = _bool("GROUP_COMPACT_CAPTION", getattr(Config, "GROUP_COMPACT_CAPTION", True))
Config.GROUP_IGNORE_UNSUPPORTED = _bool("GROUP_IGNORE_UNSUPPORTED", getattr(Config, "GROUP_IGNORE_UNSUPPORTED", True))
Config.GROUP_PROGRESS_INTERVAL = _int("GROUP_PROGRESS_INTERVAL", getattr(Config, "GROUP_PROGRESS_INTERVAL", 10))
Config.COMPACT_STATUS = _bool("COMPACT_STATUS", getattr(Config, "COMPACT_STATUS", True))
Config.PROCESS_PENDING_UPDATES = _bool("PROCESS_PENDING_UPDATES", getattr(Config, "PROCESS_PENDING_UPDATES", True))
Config.CATCHUP_DEFAULT = _int("CATCHUP_DEFAULT", getattr(Config, "CATCHUP_DEFAULT", 20))
Config.REPLY_KEYBOARD_DEFAULT = _env("REPLY_KEYBOARD_DEFAULT", getattr(Config, "REPLY_KEYBOARD_DEFAULT", "OFF"))
Config.CATCHUP_MAX = _int("CATCHUP_MAX", getattr(Config, "CATCHUP_MAX", 200))

# --- Cookies per site: an http(s) URL or a file path (Netscape format); downloads and the AI use them ---
for _name in ("COOKIE_URL", "YOUTUBE_COOKIE_URL", "INSTAGRAM_COOKIE_URL", "TIKTOK_COOKIE_URL", "TWITTER_COOKIE_URL",
              "FACEBOOK_COOKIE_URL", "VK_COOKIE_URL"):
    if os.environ.get(_name):
        setattr(Config, _name, os.environ[_name])

# --- AI buddy (off until AI_PROVIDER, AI_API_KEY and AI_MODEL are set) -----------
for _name in ("AI_PROVIDER", "AI_API_KEY", "AI_BASE_URL", "AI_MODEL", "AI_EXTRA_BODY", "AI_EFFORT",
              "AI_PERSONA_NAME", "AI_PERSONA_FILE", "AI_EXTRA_PROMPT", "AI_NOTES_DIR", "AI_PRIVATE_USERS", "AI_MEMBER_NAMES",
              "STT_BASE_URL", "STT_API_KEY", "STT_MODEL", "STT_LANGUAGE", "AI_LANGUAGE", "AI_TRAITS_HEADING",
              "AI_QUIET_HOURS", "AI_GLANCE_DELAY", "AI_WORDS_DOWNLOAD", "AI_WORDS_PROMISE", "AI_WORDS_HANDOVER",
              "AI_WORDS_SITES", "TTS_BASE_URL", "TTS_API_KEY", "TTS_MODEL", "TTS_VOICE", "TTS_RATE", "TTS_PITCH",
              "CIRCLE_IMAGE", "AI_FALLBACK_MODEL", "AI_REASONING", "AI_VISION", "AI_VISION_MODEL", "AI_VISION_PROVIDER", "AI_VISION_BASE_URL",
              "AGENT_SANDBOX", "AGENT_DOCKER_IMAGE", "AGENT_DOCKER_NETWORK", "AI_LEARN_PROFILES", "AI_LORE", "AI_LINK_WATCH", "AI_REASONING_ADDRESSED",
              "AI_PROACTIVE_WINDOW", "TTS_PROVIDER", "TTS_GEMINI_MODEL", "TTS_GEMINI_TIMEOUT", "TTS_GEMINI_VOICE", "TTS_QWEN_SPACE",
              "TTS_QWEN_SPEAKER", "HF_TOKEN", "GEMINI_API_KEY", "AI_VISION_API_KEY"):
    setattr(Config, _name, _env(_name, getattr(Config, _name, None)))
for _name, _default in (("AI_MAX_TOKENS", 2000), ("AI_COMMENT_COOLDOWN", 120), ("AI_MAX_REPLIES_PER_HOUR", 0),
                        ("AI_HISTORY_SIZE", 40), ("AI_CONVERSATION_COOLDOWN", 90), ("AI_PAUSE_DEFAULT_MINUTES", 30), ("AI_SUMMARY_EVERY", 30), ("AI_SUMMARY_MIN_MESSAGES", 6), ("AI_CONTEXT_MESSAGES", 20), ("AI_GROUP_CONTEXT_MESSAGES", 12), ("AI_CHAT_MAX_TOKENS", 700), ("AI_TPM", 0), ("AI_VIDEO_AUDIO_SECONDS", 600), ("AI_VIDEO_FRAMES", 16), ("AI_VIDEO_FRAME_PX", 256), ("AI_VIDEO_MAX_MB", 100), ("AI_STALE_SECONDS", 180), ("AI_TOOL_STEPS", 2), ("AI_NOTES_MAX", 30), ("STT_MAX_SECONDS", 600), ("AI_LEARN_EVERY", 25), ("AI_LEARN_MAX_STYLES", 60), ("AI_STICKER_COOLDOWN", 4), ("AI_SLEEP_MINUTES", 90), ("AI_LORE_MAX", 30), ("AI_PROACTIVE_HOURS", 3), ("AI_HYPE_VIEWS", 1000000), ("AI_HYPE_LIKES", 100000), ("AI_HYPE_COMMENTS", 2000), ("AI_HYPE_REPLIES", 2), ("AI_HYPE_REACTIONS", 2)):
    setattr(Config, _name, _int(_name, getattr(Config, _name, _default)))
for _name, _default in (("AI_TEMPERATURE", 0.7), ("AI_COMMENT_PROBABILITY", 0.3), ("AI_REACT_PROBABILITY", 0.1),
                        ("AI_CONVERSATION_MINUTES", 5), ("AI_TYPING_CPS", 12), ("AI_SUMMARY_IDLE_MINUTES", 20)):
    setattr(Config, _name, float(_env(_name, getattr(Config, _name, _default))))
Config.AI_ENABLED = _bool("AI_ENABLED", getattr(Config, "AI_ENABLED", True))
Config.CAPTION_EDITOR = _bool("CAPTION_EDITOR", getattr(Config, "CAPTION_EDITOR", False))
Config.STT_REPLY = _bool("STT_REPLY", getattr(Config, "STT_REPLY", True))

# --- What the owner set in Telegram with /setup (HELPERS/bot_settings.py) wins over the above ---------
try:
    from HELPERS import bot_settings as _bot_settings
    _bot_settings.apply()
except Exception as _e:  # never stop the bot from starting
    print(f"⚠️ /setup settings not loaded: {_e}")
