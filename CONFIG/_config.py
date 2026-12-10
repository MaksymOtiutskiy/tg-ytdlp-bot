# Main Configuration
# This file combines all configuration classes into one unified Config class

from CONFIG.commands import CommandsConfig
from CONFIG.messages import Messages, safe_get_messages
from CONFIG.domains import DomainsConfig
from CONFIG.limits import LimitsConfig

###########################################################
#        START FILL IN YOUR CUSTOM VALUES HERE
###########################################################
class Config(object):
    #######################################################    
    # IMPORTANT (REQUIRED) SETTINGS - start filling settings here
    #######################################################        
    # Your bot name - Required (str)
    BOT_NAME = "tgytdlp_test_bot"
    # A name for users - Required (str)
    BOT_NAME_FOR_USERS = "tgytdlp_bot" #name in database
    # List of administrator IDs
    ADMIN = [00000000, 111111111111]
    # Add allowed group IDs - Only these groups will be served by the bot
    ALLOWED_GROUP = [-100111111111111, -1002222222222222]
    # API ID Telegram
    API_ID = 00000000000000
    # API HASH Telegram
    API_HASH = "abc0000000000000000000"
    # Bot token
    BOT_TOKEN = "00000000000:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    # Mini-app URL
    MINIAPP_URL = "https://t.me/tgytdlp_test_bot/?startapp"
    # Channel ID for logs (you can use the same 1 channel ID for all LOGS)
    LOGS_ID = -100111111111111  # Channel ID for logs
    LOGS_VIDEO_ID = -100111111111111  # Channel ID for video logs
    LOGS_NSFW_ID = -100111111111111  # Channel ID for video logs with NSWF tags
    LOGS_IMG_ID = -100111111111111  # Channel ID for media command logs /img 
    LOGS_PAID_ID = -100111111111111  # Channel ID for paid media logs
    LOG_EXCEPTION = -100111111111111  # Channel ID for exception logs
    # Channel ID to subscribe to
    SUBSCRIBE_CHANNEL = -100222222222222222222
    # Add subscription channel - Required (str)
    SUBSCRIBE_CHANNEL_URL = "https://t.me/+abcdef"
    # Branding / UI text overrides (optional).
    # These values are used by translations via placeholders.
    REQUIRED_CHANNEL_MENTION = "@tg_ytdlp"
    CREDITS_MANAGED_BY = "@iilililiiillliiliililliilliliiil"
    CREDITS_BOTS = "🇮🇹 @tgytdlp_it_bot\n🇦🇪 @tgytdlp_uae_bot\n🇬🇧 @tgytdlp_uk_bot\n🇫🇷 @tgytdlp_fr_bot"
    # Session string пользователя для чтения admin logs канала (опционально)
    # Боты не могут читать admin logs, поэтому нужна пользовательская сессия
    # Для генерации session string запустите: python generate_session_string.py
    # User session string for reading the channel's admin logs (optional)
    # Bots cannot read admin logs, so a user session is required
    # To generate a session string, run: python generate_session_string.py
    CHANNEL_GUARD_SESSION_STRING = ""
    #######################################################
    ###########################################################
    # FOR DOCKER DEPLOYMENT YOU CAN STOP FILL IN HERE
    ###########################################################
    # Firebase initialization
    USE_FIREBASE = False
    # your firebase DB path
    BOT_DB_PATH = f"bot/{BOT_NAME_FOR_USERS}/"
    VIDEO_CACHE_DB_PATH = f"bot/video_cache"
    PLAYLIST_CACHE_DB_PATH = f"bot/video_cache/playlists"
    IMAGE_CACHE_DB_PATH = f"bot/video_cache/images"    
    # Firebase Config - Required (str for all)
    # Firebase settings
    FIREBASE_USER = "XXX@gmail.com"
    FIREBASE_PASSWORD = "XXXXXXXXXXXXXXXxx"
    FIREBASE_CONF = {
        "apiKey": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
        "authDomain": "XXXXXXXXXXXX.firebaseapp.com",
        "projectId": "XXXXXXXXXX-0000000000",
        "storageBucket": "XXXXXXXXXXXXXX-0000000000.firebasestorage.app",
        "messagingSenderId": "0000000000000000",
        "appId": "1:0000000000000:web:00000000000000a",
        "databaseURL": "https://XXXXXXXXXXXXXX-000000000-default-rtdb.europe-west1.firebasedatabase.app"
    }
    ########################################################    
    ########################################################
    # OPTIONAL (NOT REQUIRED) SETTINGS - you can stop here
    ########################################################    
    # Cookie file URL
    # For Docker setup: served by configuration-webserver container
    # EX: "http://configuration-webserver/cookies/cookie.txt"
    COOKIE_URL = "http://configuration-webserver/cookies/cookie.txt"
    # YouTube cookies URLs - main URL and backups
    # The bot will check cookies in the order: YOUTUBE_COOKIE_URL, YOUTUBE_COOKIE_URL_1, YOUTUBE_COOKIE_URL_2, etc. up to 10
    # If one URL does not work or the cookies are expired, the bot will automatically try the next one
    YOUTUBE_COOKIE_URL = "http://configuration-webserver/cookies/youtube.txt"
    YOUTUBE_COOKIE_URL_1 = "http://configuration-webserver/cookies/youtube-1.txt"
    YOUTUBE_COOKIE_URL_2 = "http://configuration-webserver/cookies/youtube-[N=2-9].txt"
    #YOUTUBE_COOKIE_URL_2 = "http://configuration-webserver/cookies/youtube-2.txt"
    #YOUTUBE_COOKIE_URL_3 = "http://configuration-webserver/cookies/youtube-3.txt"
    #YOUTUBE_COOKIE_URL_4 = "http://configuration-webserver/cookies/youtube-4.txt"
    #YOUTUBE_COOKIE_URL_5 = "http://configuration-webserver/cookies/youtube-5.txt"
    #YOUTUBE_COOKIE_URL_6 = "http://configuration-webserver/cookies/youtube-6.txt"
    #YOUTUBE_COOKIE_URL_7 = "http://configuration-webserver/cookies/youtube-7.txt"
    #YOUTUBE_COOKIE_URL_8 = "http://configuration-webserver/cookies/youtube-8.txt"
    #YOUTUBE_COOKIE_URL_9 = "http://configuration-webserver/cookies/youtube-9.txt"    
    YOUTUBE_COOKIE_URL_10 = "http://configuration-webserver/cookies/youtube-10.txt"
    YOUTUBE_COOKIE_ORDER = "round_robin" # random, round_robin
    # YouTube test URL for cookie validation
    YOUTUBE_COOKIE_TEST_URL = "https://www.youtube.com/watch?v=_GuOjXYl5ew" #youtube official video
    #YOUTUBE_COOKIE_TEST_URL = "https://youtu.be/XqZsoesa55w"  # Baby Shark Dance
    #YOUTUBE_COOKIE_TEST_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - short video
    INSTAGRAM_COOKIE_URL = "http://configuration-webserver/cookies/instagram.txt"
    TIKTOK_COOKIE_URL = "http://configuration-webserver/cookies/tiktok.txt"
    FACEBOOK_COOKIE_URL = "http://configuration-webserver/cookies/facebook.txt"
    TWITTER_COOKIE_URL = "http://configuration-webserver/cookies/twitter.txt"
    VK_COOKIE_URL = "http://configuration-webserver/cookies/vk.txt"
    # Do not chanege this
    COOKIE_FILE_PATH = "TXT/cookie.txt"
    # Do not chanege this
    PIC_FILE_PATH = "pic.jpg"
    FIREBASE_CACHE_FILE = "dump.json"
    RELOAD_CACHE_EVERY = 1 # in hours
    DOWNLOAD_FIREBASE_SCRIPT_PATH = "DATABASE/download_firebase.py"
    AUTO_CACHE_RELOAD_ENABLED = True # Enable/disable automatic cache reloading
    ########################################################
    # Proxy configuration
    PROXY_TYPE="http" # http, https, socks4, socks5, socks5h
    PROXY_IP="X.X.X.X"
    PROXY_PORT=3128
    PROXY_USER="XXXXXXXX"
    PROXY_PASSWORD="XXXXXXXXX"
    # Additional Proxy configuration  
    PROXY_2_TYPE="socks5" # http, https, socks4, socks5, socks5h
    PROXY_2_IP="X.X.X.X"
    PROXY_2_PORT=3128
    PROXY_2_USER="XXXXXXXX"
    PROXY_2_PASSWORD="XXXXXXXXX"
    # Proxy selection method for /proxy on command
    PROXY_SELECT = "round_robin" # random, round_robin
    ########################################################
    # PO Token Provider configuration for YouTube
    # Enable PO token provider for YouTube domains
    YOUTUBE_POT_ENABLED = True
    # PO token provider server URL (Docker container)
    # For Docker Compose, service name is "bgutil-provider"
    YOUTUBE_POT_BASE_URL = "http://bgutil-provider:4416"
    # Disable innertube if tokens stop working
    YOUTUBE_POT_DISABLE_INNERTUBE = False
    # JavaScript runtime(s) yt-dlp may use to solve YouTube's n/sig challenge (HELPERS/js_runtime.py).
    # None = enable deno, node (>= 22), quickjs and bun; yt-dlp uses the first one that is installed.
    # Example: "node" or "deno:/usr/local/bin/deno"
    YTDLP_JS_RUNTIMES = None
    # Remote solver scripts yt-dlp may fetch when the yt-dlp-ejs package is missing, e.g. "ejs:github"
    YTDLP_REMOTE_COMPONENTS = None
    ###########################################################
    #        STOP FILL IN YOUR CUSTOM VALUES HERE
    ###########################################################
    # Commands configuration
    DOWNLOAD_COOKIE_COMMAND = CommandsConfig.DOWNLOAD_COOKIE_COMMAND
    PROXY_COMMAND = CommandsConfig.PROXY_COMMAND
    SUBS_COMMAND = CommandsConfig.SUBS_COMMAND
    CHECK_COOKIE_COMMAND = CommandsConfig.CHECK_COOKIE_COMMAND
    SAVE_AS_COOKIE_COMMAND = CommandsConfig.SAVE_AS_COOKIE_COMMAND
    AUDIO_COMMAND = CommandsConfig.AUDIO_COMMAND
    UNCACHE_COMMAND = CommandsConfig.UNCACHE_COMMAND
    PLAYLIST_COMMAND = CommandsConfig.PLAYLIST_COMMAND
    FORMAT_COMMAND = CommandsConfig.FORMAT_COMMAND
    MEDIINFO_COMMAND = CommandsConfig.MEDIINFO_COMMAND
    SETTINGS_COMMAND = CommandsConfig.SETTINGS_COMMAND
    COOKIES_FROM_BROWSER_COMMAND = CommandsConfig.COOKIES_FROM_BROWSER_COMMAND
    BLOCK_USER_COMMAND = CommandsConfig.BLOCK_USER_COMMAND
    UNBLOCK_USER_COMMAND = CommandsConfig.UNBLOCK_USER_COMMAND
    BAN_TIME_COMMAND = CommandsConfig.BAN_TIME_COMMAND
    RUN_TIME = CommandsConfig.RUN_TIME
    GET_USER_LOGS_COMMAND = CommandsConfig.GET_USER_LOGS_COMMAND
    CLEAN_COMMAND = CommandsConfig.CLEAN_COMMAND
    USAGE_COMMAND = CommandsConfig.USAGE_COMMAND
    TAGS_COMMAND = CommandsConfig.TAGS_COMMAND
    BROADCAST_MESSAGE = CommandsConfig.BROADCAST_MESSAGE
    GET_USER_DETAILS_COMMAND = CommandsConfig.GET_USER_DETAILS_COMMAND
    SPLIT_COMMAND = CommandsConfig.SPLIT_COMMAND
    RELOAD_CACHE_COMMAND = CommandsConfig.RELOAD_CACHE_COMMAND
    AUTO_CACHE_COMMAND = CommandsConfig.AUTO_CACHE_COMMAND
    SEARCH_COMMAND = CommandsConfig.SEARCH_COMMAND
    KEYBOARD_COMMAND = CommandsConfig.KEYBOARD_COMMAND
    LINK_COMMAND = CommandsConfig.LINK_COMMAND
    IMG_COMMAND = CommandsConfig.IMG_COMMAND
    ADD_BOT_TO_GROUP_COMMAND = CommandsConfig.ADD_BOT_TO_GROUP_COMMAND
    NSFW_COMMAND = CommandsConfig.NSFW_COMMAND
    ARGS_COMMAND = CommandsConfig.ARGS_COMMAND
    LIST_COMMAND = CommandsConfig.LIST_COMMAND
    
    # Messages configuration - using dynamic loading
    @classmethod
    def get_messages(cls, user_id=None, language_code=None):
        """Get messages instance for user or language"""
        return safe_get_messages(user_id, language_code)
    
    @classmethod
    def get_message(cls, message_key, user_id=None, language_code=None):
        """Get specific message for user or language"""
        messages = cls.get_messages(user_id, language_code)
        return getattr(messages, message_key, f"[{message_key}]")
    
    # Domains configuration
    GREYLIST = DomainsConfig.GREYLIST
    BLACK_LIST = DomainsConfig.BLACK_LIST
    PORN_DOMAINS_FILE = DomainsConfig.PORN_DOMAINS_FILE
    PORN_KEYWORDS_FILE = DomainsConfig.PORN_KEYWORDS_FILE
    SUPPORTED_SITES_FILE = DomainsConfig.SUPPORTED_SITES_FILE
    UPDATE_PORN_SCRIPT_PATH = DomainsConfig.UPDATE_PORN_SCRIPT_PATH
    WHITELIST = DomainsConfig.WHITELIST
    NO_COOKIE_DOMAINS = DomainsConfig.NO_COOKIE_DOMAINS
    PROXY_DOMAINS = DomainsConfig.PROXY_DOMAINS    
    PROXY_2_DOMAINS = DomainsConfig.PROXY_2_DOMAINS    
    TIKTOK_DOMAINS = DomainsConfig.TIKTOK_DOMAINS
    CLEAN_QUERY = DomainsConfig.CLEAN_QUERY
    PIPED_DOMAIN = DomainsConfig.PIPED_DOMAIN
    # Messages configuration (additional) - now handled dynamically
    
    # Limits configuration
    MAX_FILE_SIZE_GB = LimitsConfig.MAX_FILE_SIZE_GB
    DOWNLOAD_TIMEOUT = LimitsConfig.DOWNLOAD_TIMEOUT
    MAX_SUB_QUALITY = LimitsConfig.MAX_SUB_QUALITY
    MAX_SUB_DURATION = LimitsConfig.MAX_SUB_DURATION
    MAX_SUB_SIZE = LimitsConfig.MAX_SUB_SIZE
    MAX_PLAYLIST_COUNT = LimitsConfig.MAX_PLAYLIST_COUNT
    MAX_TIKTOK_COUNT = LimitsConfig.MAX_TIKTOK_COUNT
    MAX_VIDEO_DURATION = LimitsConfig.MAX_VIDEO_DURATION
    MAX_IMG_FILES = LimitsConfig.MAX_IMG_FILES
    GROUP_MULTIPLIER = LimitsConfig.GROUP_MULTIPLIER
    NSFW_STAR_COST = LimitsConfig.NSFW_STAR_COST

    STAR_RECEIVER = 7360853    
    # PO Token Provider configuration - these are defined above in the main config
    # No need to duplicate them here as they are already accessible
    #######################################################

    # Rate limiting configuration - moved to CONFIG/limits.py
    # Import from LimitsConfig for backward compatibility
    from CONFIG.limits import LimitsConfig
    RATE_LIMIT_PER_MINUTE = LimitsConfig.RATE_LIMIT_PER_MINUTE
    RATE_LIMIT_PER_HOUR = LimitsConfig.RATE_LIMIT_PER_HOUR
    RATE_LIMIT_PER_DAY = LimitsConfig.RATE_LIMIT_PER_DAY
    #######################################################
    # Group chats and resource usage
    # Default UI language for chats that have not chosen one (en, uk, ru, ...)
    DEFAULT_LANGUAGE = "en"
    # In groups, download right away instead of showing the quality menu
    # (the menu is still available in private chat and via /format)
    GROUP_AUTO_DOWNLOAD = True
    GROUP_COMPACT_CAPTION = True      # groups: title, description and link only (no tags, no bot credit)
    # yt-dlp format used for automatic group downloads (None = up to 720p)
    GROUP_DEFAULT_FORMAT = None
    # In groups, silently ignore links that no downloader supports
    GROUP_IGNORE_UNSUPPORTED = True
    # Minimum seconds between progress message edits in groups (Telegram flood limits)
    GROUP_PROGRESS_INTERVAL = 10
    # How many downloads may run at the same time (0 = unlimited, 1 = one by one)
    MAX_CONCURRENT_DOWNLOADS = 0
    # One status message per download, edited through all stages instead of sending new ones
    # (in groups it is deleted when the video arrives; no pinning)
    COMPACT_STATUS = True
    # Process updates that arrived while the bot was offline (needs the session file to survive restarts)
    PROCESS_PENDING_UPDATES = True
    # /catchup: default and maximum number of recent group messages to re-check for links
    CATCHUP_DEFAULT = 20
    CATCHUP_MAX = 200
    #######################################################
    # Reply keyboard (/clean /cookie /settings buttons) for users who never ran /keyboard:
    # "OFF" (default), "1x3", "2x3" or "FULL"
    REPLY_KEYBOARD_DEFAULT = "OFF"

    # AI buddy in groups - a chat member with a character, for fun.
    # Off until the owner sets provider, key and model. Any OpenAI-compatible API
    # (OpenAI, NVIDIA, OpenRouter, Groq, Ollama...) or Anthropic.
    AI_ENABLED = True
    AI_PROVIDER = None                # "openai" (any OpenAI-compatible) | "anthropic"
    AI_API_KEY = None                 # key for that provider (better: environment variable)
    AI_BASE_URL = None                # e.g. https://integrate.api.nvidia.com/v1
    AI_MODEL = None                   # model id as the provider spells it
    AI_TEMPERATURE = 0.7              # OpenAI-compatible APIs only
    AI_EXTRA_BODY = None              # extra JSON fields for the OpenAI-compatible request
    AI_EFFORT = None                  # Anthropic only: low | medium | high (models that support it)
    AI_MAX_TOKENS = 2000
    AI_COMMENT_PROBABILITY = 0.3      # chance to comment on a video it sent (0..1)
    AI_COMMENT_COOLDOWN = 120         # seconds between unprompted video comments in a chat
    AI_REACT_PROBABILITY = 0.1        # base chance that an ordinary message makes it glance at the chat later
    AI_GLANCE_DELAY = "20-150"        # seconds until such a glance (shorter while it is attentive)
    AI_QUIET_HOURS = None             # e.g. "1-8": no unprompted glances in these hours
    AI_TYPING_CPS = 12                # typing speed: pause before a reply is sent (0 = none)
    AI_LANGUAGE = None                # fallback language of the persona (default DEFAULT_LANGUAGE)
    AI_TRAITS_HEADING = None          # heading above the traits it adds to its persona
    AI_CONVERSATION_MINUTES = 5       # after a mention, keep listening to the chat this long
    AI_CONVERSATION_COOLDOWN = 90     # in a conversation, not addressed: at most one reply per N seconds
    AI_MEMBER_NAMES = None            # names people use for each other ("Max,Ann"): such messages are not for the bot
    AI_PAUSE_DEFAULT_MINUTES = 30     # "take a break" without a time
    AI_SUMMARY_IDLE_MINUTES = 20      # after this long without messages the persona updates its notes about the chat
    AI_SUMMARY_EVERY = 30             # ...or after this many new messages (0 = only after a pause)
    AI_SUMMARY_MIN_MESSAGES = 6       # fewer new messages are not worth a note
    AI_CONTEXT_MESSAGES = 20          # latest messages sent to the model with every request (notes cover the rest)
    AI_GROUP_CONTEXT_MESSAGES = 12    # group messages shown in a private chat with a member of that group
    AI_CHAT_MAX_TOKENS = 700          # answer length limit for chat replies
    AI_TPM = 0                        # provider's tokens per minute (Groq free: 6000-8000); spontaneous remarks wait
    AI_FALLBACK_MODEL = ""            # model tried when the main one is rate limited, e.g. openai/gpt-oss-120b
    AI_REASONING = None               # reasoning effort; None = "none" for qwen on Groq (thinking eats the budget)
    AI_VISION = "on"                  # look at photos, stickers and GIFs (each file once, cached); "off" = only labels
    AI_VISION_MODEL = ""              # model that sees pictures; empty = the provider's default, or AI_MODEL without a separate service
    AI_LEARN_EVERY = 25               # learn the chat's phrasing and impressions of people every N human messages (0 = off)
    AI_LEARN_PROFILES = "on"          # keep per-chat impressions of how each person talks; "off" = phrasing only
    AI_LEARN_MAX_STYLES = 60          # phrasing habits kept per chat (the rarest are dropped)
    AI_STICKER_COOLDOWN = 4           # a sticker sent within the last N stickers is less likely to be picked again
    AI_VISION_PROVIDER = ""           # gemini / groq / openrouter / openai / mistral; empty = guessed from AI_VISION_API_KEY's prefix
    AI_VISION_BASE_URL = ""           # any other OpenAI-compatible vision service; overrides the provider's address
    AI_VISION_API_KEY = ""            # its key (set in the environment, never in this file)
    AI_VIDEO_AUDIO_SECONDS = 600      # seconds of a video's sound transcribed (0 = none); long speech is cut for the prompt
    AI_VIDEO_FRAMES = 16              # frames of a video in one contact sheet (duplicates dropped, each with its time)
    AI_VIDEO_FRAME_PX = 256           # width of one frame in the sheet
    AI_VIDEO_MAX_MB = 100             # a video someone sent is looked at in full up to this size (else its thumbnail)
    AI_STALE_SECONDS = 180            # messages older than this (missed while the bot was down) are not answered
    AI_LINK_WATCH = "on"              # watch videos behind links another bot downloads (small copy, cached per video)
    AI_HYPE_VIEWS = 1000000           # a skipped link with this many views, likes or comments is looked at anyway
    AI_HYPE_LIKES = 100000
    AI_HYPE_COMMENTS = 2000
    AI_HYPE_REPLIES = 2               # ...and so is one that this many messages answer (0 = off)
    AI_HYPE_REACTIONS = 2             # ...or that gets this many reactions (the bot must be an admin to see them; 0 = off)
    AI_REASONING_ADDRESSED = "default"  # let the model think when someone talks to the bot directly ("off" = never)
    AI_LORE = "on"                    # keyword-triggered notes ("world info"), rebuilt during long silences
    AI_LORE_MAX = 30                  # lore entries per chat
    AI_SLEEP_MINUTES = 90             # silence after which the memory is reworked in the background (0 = never)
    AI_PROACTIVE_HOURS = 3            # talk first after this many hours of silence (0 = never)
    AI_PROACTIVE_WINDOW = "10-23"     # only in these hours
    GEMINI_API_KEY = ""               # Google AI Studio key: pictures and speech through Gemini (set in the environment)
    TTS_PROVIDER = "auto"             # first speech engine to try: auto (Gemini with a key, else edge-tts) / gemini / edge / openai / qwen; the rest are fallbacks
    TTS_GEMINI_MODEL = "gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts"  # tried in order (lite: ~3 s; 2.5: better Ukrainian but 30-60 s)
    TTS_GEMINI_TIMEOUT = 25           # seconds one Gemini speech model may take before the next engine is tried
    TTS_GEMINI_VOICE = ""             # fixed Gemini voice; empty = the persona picks one for its character
    TTS_QWEN_SPACE = "https://qwen-qwen3-tts.hf.space"  # Qwen3-TTS public Space (no key; no Ukrainian)
    TTS_QWEN_SPEAKER = "Ryan"         # Aiden Dylan Eric Ryan Uncle_fu (male), Ono_anna Serena Sohee Vivian (female)
    HF_TOKEN = None                   # optional: raises the Space's free GPU quota
    AI_PRIVATE_USERS = None           # who may chat with the persona in private: None = admins (ADMIN),
                                      # "123,456" = these ids, "all" = everyone, "off" = nobody
    AI_MAX_REPLIES_PER_HOUR = 0       # 0 = no limit
    AI_HISTORY_SIZE = 40              # recent chat messages given as context/style
    AI_TOOL_STEPS = 2                 # model calls per answer when it asks for the command list
    AI_NOTES_MAX = 30                 # self-notes the persona keeps about its own character
    AI_PERSONA_NAME = None            # name it calls itself and answers to
    AI_PERSONA_FILE = None            # character file (also /etc/secrets/ai_persona.txt, CONFIG/ai_persona.txt)
    AI_EXTRA_PROMPT = ""              # extra notes about the chat
    # Voice messages -> text (any OpenAI-compatible /audio/transcriptions API, e.g. Groq Whisper)
    STT_BASE_URL = None               # e.g. https://api.groq.com/openai/v1
    STT_API_KEY = None
    STT_MODEL = None                  # e.g. whisper-large-v3-turbo
    STT_LANGUAGE = None               # optional hint, e.g. "uk"
    STT_REPLY = True                  # reply to a voice message with its text
    TTS_VOICE = None                  # voice replies: e.g. uk-UA-OstapNeural (edge-tts); None = by language
    TTS_BASE_URL = None               # OpenAI-compatible speech API instead of edge-tts
    TTS_API_KEY = None
    TTS_MODEL = None
    CIRCLE_IMAGE = None               # picture for round video messages (default: the bot's profile photo)
    # AI agent sandbox (HELPERS/agent_sandbox.py = WASI, HELPERS/sandbox_docker.py = Docker)
    AGENT_SANDBOX = "auto"            # auto = Docker if the docker CLI reaches a daemon, else WASI (no run_shell);
                                      # docker = same, but warns when Docker is missing; wasi = never Docker
    AGENT_DOCKER_IMAGE = "tg-bot-sandbox"  # tg-bot-sandbox = built once from docker/sandbox/ (python 3.12 + ffmpeg);
                                      # any other image is pulled as usual
    AGENT_DOCKER_NETWORK = "off"      # on = the container gets internet (pip/apt inside it); off = --network none
    #######################################################
    # Dashboard configuration
    DASHBOARD_PORT = 5555
    DASHBOARD_USERNAME = "admin"
    DASHBOARD_PASSWORD = "admin123"
    ACTIVE_SESSIONS_FILE = "CONFIG/.active_sessions.json"
    #######################################################
