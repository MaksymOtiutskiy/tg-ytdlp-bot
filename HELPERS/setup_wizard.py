"""
First setup of the bot from Telegram: the owner answers questions, the bot keeps the answers
(HELPERS/bot_settings.py) and uses them at once.

- /setup in a private chat (hidden: not in the command list). Only the bot's admins.
- When no owner is configured (OWNER_ID / ADMIN_IDS), the bot writes a one-time code to its log at
  start: "/setup <code>" in a private chat makes the sender the owner. Only someone who sees the
  server's log can claim the bot.
- The first time the owner writes to the bot, it offers the setup once.
- /setup in a group (by an admin of the bot) adds that group to the groups the bot serves.

Keys and tokens the owner sends are deleted from the chat right after reading and are only ever
shown masked.
"""

import os
import re
import secrets
import threading
import time

from pyrogram import filters
from pyrogram.types import InlineKeyboardButton as Btn
from pyrogram.types import InlineKeyboardMarkup

from CONFIG.config import Config
from HELPERS import bot_settings
from HELPERS.logger import logger

# ---------------------------------------------------------------------------
# Texts (owner-facing; other languages fall back to English)
# ---------------------------------------------------------------------------

T = {
    "uk": {
        "offer": "👋 Привіт! Я ще не налаштований. Пройдімо коротке налаштування: мова, групи, ШІ, характер, голос. "
                 "Займе кілька хвилин, будь-що можна пропустити.\nПовернутися до нього можна будь-коли: /setup",
        "start": "▶️ Почати", "later": "Пізніше", "skip": "Пропустити ⏭", "keep": "Залишити як є", "exit": "✖️ Вийти",
        "done": "Готово ➡️", "now": "Зараз: {value}", "saved": "✅ {title}: {value}",
        "later_ok": "Добре. Коли захочеш: /setup",
        "exit_ok": "Налаштування перервано, збережене лишається. Продовжити: /setup",
        "menu": "⚙️ Що налаштуємо?", "all": "🔁 Пройти все", "reset": "🗑 Скинути все",
        "reset_ask": "Скинути всі налаштування, зроблені в /setup? Лишиться те, що задано на сервері (.env).",
        "reset_yes": "Так, скинути", "reset_ok": "🗑 Скинуто. Діє те, що задано на сервері.",
        "claim_hint": "Щоб стати власником бота, надішли /setup з кодом, який бот записав у свій журнал при запуску.",
        "claim_ok": "👑 Тепер ти власник цього бота.",
        "finish": "🎉 Готово! Ось що налаштовано:\n{summary}\n\nЗмінити будь-що: /setup",
        "nothing": "нічого не змінено",
        "group_added": "✅ Тепер я працюю в цій групі. Щоб я бачив усі повідомлення, зроби мене адміном.",
        "group_known": "Я вже працюю в цій групі.",
        "group_dm": "✅ Додано групу «{title}».",
        "s_lang": "🌐 Мова", "s_groups": "👥 Групи", "s_ai": "🤖 ШІ", "s_vision": "👁 Зір", "s_deep": "🧠 Розумна модель",
        "s_persona": "🎭 Характер", "s_voice": "🎙 Голос", "s_nsfw": "🔞 NSFW", "s_status": "🟢 Статус",
        "s_rights": "🛡 Права", "s_commands": "📋 Команди",
        "q_lang": "🌐 Якою мовою мені говорити за замовчуванням?",
        "q_groups": "👥 Групи. Додай мене в групу і напиши там /setup (як адміна, щоб я бачив повідомлення).\n"
                    "Зараз я працюю в: {groups}",
        "no_groups": "ще ніде",
        "server_group": "(задано на сервері)",
        "q_ai_provider": "🤖 Хто буде моїм мозком? Groq безкоштовний і швидкий — раджу почати з нього.",
        "ai_off": "Без ШІ (тільки скачування)",
        "q_ai_key": "🔑 Надішли API-ключ {title}. Отримати: {url}\nПовідомлення з ключем я одразу видалю.",
        "q_ai_model": "🧩 Яку модель {title} брати?",
        "q_ai_model_custom": "Напиши назву моделі так, як її пише провайдер.",
        "other_model": "✏️ Інша модель",
        "testing": "⏳ Перевіряю…",
        "test_ok": "✅ {title} відповідає ({seconds:.1f} с).",
        "test_fail": "❌ Не вийшло: {error}",
        "retry_key": "🔑 Інший ключ", "retry_model": "🧩 Інша модель", "anyway": "Далі все одно",
        "q_vision_key": "👁 Окремий безкоштовний ключ Google Gemini, щоб я бачив фото, гіфки й відео і говорив "
                        "кращим голосом? Отримати: https://aistudio.google.com/apikey",
        "q_deep_key": "🧠 Ключ NVIDIA для розумної моделі на прямі питання й відео (безкоштовно, 6–15 с на відповідь, "
                      "звичайна болтовня лишається швидкою). Отримати: https://build.nvidia.com",
        "q_persona_name": "🎭 Як мене звати в чаті? (на це ім'я я відгукуватимусь)",
        "q_persona_kind": "📝 Мій характер: як я говорю, що люблю, чого не роблю. Звідки його взяти?",
        "persona_text_btn": "Напишу текстом", "persona_doc_btn": "Посилання на Google Doc",
        "q_persona_text": "Надішли опис характеру одним повідомленням або файлом .txt.",
        "q_persona_doc": "Надішли посилання на Google Doc (доступ «усі, хто має посилання, можуть переглядати»).",
        "persona_read": "✅ Прочитав характер ({chars} символів).",
        "persona_fail": "❌ Не можу прочитати документ: {error}. Перевір доступ за посиланням.",
        "q_voice": "🎙 Відповідати іноді голосовими?",
        "q_nsfw": "🔞 Перевіряти кадри відео ШІ і розмивати оголеність? (позначки 18+ від самих соцмереж діють завжди)",
        "nsfw_auto": "Авто (якщо є окремий ключ зору)", "on": "Так", "off": "Ні",
        "q_status": "🟢 Показувати в профілі бота статус «На зв'язку» / «Відпочиває»?",
        "q_rights": "🛡 Хто в групі може ставити паузу, вмикати розмиття NSFW тощо?",
        "rights_all": "Усі учасники", "rights_admins": "Тільки адміни",
        "q_commands": "📋 Показувати підказки команд, коли в чаті набирають «/»?",
        "bad_text": "Не схоже на те, що я питав. Спробуй ще раз або натисни «Пропустити».",
    },
    "ru": {
        "offer": "👋 Привет! Я ещё не настроен. Пройдём короткую настройку: язык, группы, ИИ, характер, голос. "
                 "Займёт несколько минут, всё можно пропустить.\nВернуться к ней можно в любой момент: /setup",
        "start": "▶️ Начать", "later": "Позже", "skip": "Пропустить ⏭", "keep": "Оставить как есть", "exit": "✖️ Выйти",
        "done": "Готово ➡️", "now": "Сейчас: {value}", "saved": "✅ {title}: {value}",
        "later_ok": "Хорошо. Когда захочешь: /setup",
        "exit_ok": "Настройка прервана, сохранённое остаётся. Продолжить: /setup",
        "menu": "⚙️ Что настроим?", "all": "🔁 Пройти всё", "reset": "🗑 Сбросить всё",
        "reset_ask": "Сбросить все настройки, сделанные в /setup? Останется то, что задано на сервере (.env).",
        "reset_yes": "Да, сбросить", "reset_ok": "🗑 Сброшено. Действует то, что задано на сервере.",
        "claim_hint": "Чтобы стать владельцем бота, отправь /setup с кодом, который бот записал в свой журнал при запуске.",
        "claim_ok": "👑 Теперь ты владелец этого бота.",
        "finish": "🎉 Готово! Вот что настроено:\n{summary}\n\nИзменить что угодно: /setup",
        "nothing": "ничего не изменено",
        "group_added": "✅ Теперь я работаю в этой группе. Чтобы я видел все сообщения, сделай меня админом.",
        "group_known": "Я уже работаю в этой группе.",
        "group_dm": "✅ Добавлена группа «{title}».",
        "s_lang": "🌐 Язык", "s_groups": "👥 Группы", "s_ai": "🤖 ИИ", "s_vision": "👁 Зрение", "s_deep": "🧠 Умная модель",
        "s_persona": "🎭 Характер", "s_voice": "🎙 Голос", "s_nsfw": "🔞 NSFW", "s_status": "🟢 Статус",
        "s_rights": "🛡 Права", "s_commands": "📋 Команды",
        "q_lang": "🌐 На каком языке мне говорить по умолчанию?",
        "q_groups": "👥 Группы. Добавь меня в группу и напиши там /setup (как админа, чтобы я видел сообщения).\n"
                    "Сейчас я работаю в: {groups}",
        "no_groups": "пока нигде",
        "server_group": "(задано на сервере)",
        "q_ai_provider": "🤖 Кто будет моим мозгом? Groq бесплатный и быстрый — советую начать с него.",
        "ai_off": "Без ИИ (только скачивание)",
        "q_ai_key": "🔑 Пришли API-ключ {title}. Получить: {url}\nСообщение с ключом я сразу удалю.",
        "q_ai_model": "🧩 Какую модель {title} брать?",
        "q_ai_model_custom": "Напиши название модели так, как его пишет провайдер.",
        "other_model": "✏️ Другая модель",
        "testing": "⏳ Проверяю…",
        "test_ok": "✅ {title} отвечает ({seconds:.1f} с).",
        "test_fail": "❌ Не получилось: {error}",
        "retry_key": "🔑 Другой ключ", "retry_model": "🧩 Другая модель", "anyway": "Дальше всё равно",
        "q_vision_key": "👁 Отдельный бесплатный ключ Google Gemini, чтобы я видел фото, гифки и видео и говорил "
                        "лучшим голосом? Получить: https://aistudio.google.com/apikey",
        "q_deep_key": "🧠 Ключ NVIDIA для умной модели на прямые вопросы и видео (бесплатно, 6–15 с на ответ, "
                      "обычная болтовня остаётся быстрой). Получить: https://build.nvidia.com",
        "q_persona_name": "🎭 Как меня зовут в чате? (на это имя я буду откликаться)",
        "q_persona_kind": "📝 Мой характер: как я говорю, что люблю, чего не делаю. Откуда его взять?",
        "persona_text_btn": "Напишу текстом", "persona_doc_btn": "Ссылка на Google Doc",
        "q_persona_text": "Пришли описание характера одним сообщением или файлом .txt.",
        "q_persona_doc": "Пришли ссылку на Google Doc (доступ «все, у кого есть ссылка, могут просматривать»).",
        "persona_read": "✅ Прочитал характер ({chars} символов).",
        "persona_fail": "❌ Не могу прочитать документ: {error}. Проверь доступ по ссылке.",
        "q_voice": "🎙 Отвечать иногда голосовыми?",
        "q_nsfw": "🔞 Проверять кадры видео ИИ и размывать наготу? (пометки 18+ от самих соцсетей действуют всегда)",
        "nsfw_auto": "Авто (если есть отдельный ключ зрения)", "on": "Да", "off": "Нет",
        "q_status": "🟢 Показывать в профиле бота статус «На связи» / «Отдыхает»?",
        "q_rights": "🛡 Кто в группе может ставить паузу, включать размытие NSFW и т. п.?",
        "rights_all": "Все участники", "rights_admins": "Только админы",
        "q_commands": "📋 Показывать подсказки команд, когда в чате набирают «/»?",
        "bad_text": "Не похоже на то, что я спрашивал. Попробуй ещё раз или нажми «Пропустить».",
    },
    "en": {
        "offer": "👋 Hi! I'm not set up yet. Let's do a short setup: language, groups, AI, character, voice. "
                 "It takes a few minutes and anything can be skipped.\nCome back to it any time: /setup",
        "start": "▶️ Start", "later": "Later", "skip": "Skip ⏭", "keep": "Keep as is", "exit": "✖️ Exit",
        "done": "Done ➡️", "now": "Now: {value}", "saved": "✅ {title}: {value}",
        "later_ok": "OK. Whenever you like: /setup",
        "exit_ok": "Setup stopped, what was saved stays. Continue: /setup",
        "menu": "⚙️ What shall we set up?", "all": "🔁 Go through everything", "reset": "🗑 Reset everything",
        "reset_ask": "Reset everything set in /setup? What is set on the server (.env) stays.",
        "reset_yes": "Yes, reset", "reset_ok": "🗑 Reset. The server's settings apply.",
        "claim_hint": "To become the bot's owner, send /setup with the code the bot wrote to its log at start.",
        "claim_ok": "👑 You are now the owner of this bot.",
        "finish": "🎉 Done! Here is what is set:\n{summary}\n\nChange anything: /setup",
        "nothing": "nothing changed",
        "group_added": "✅ I work in this group now. Make me an admin so I see all messages.",
        "group_known": "I already work in this group.",
        "group_dm": "✅ Added the group “{title}”.",
        "s_lang": "🌐 Language", "s_groups": "👥 Groups", "s_ai": "🤖 AI", "s_vision": "👁 Vision", "s_deep": "🧠 Smart model",
        "s_persona": "🎭 Character", "s_voice": "🎙 Voice", "s_nsfw": "🔞 NSFW", "s_status": "🟢 Status",
        "s_rights": "🛡 Permissions", "s_commands": "📋 Commands",
        "q_lang": "🌐 Which language should I speak by default?",
        "q_groups": "👥 Groups. Add me to a group and send /setup there (as an admin, so I see messages).\n"
                    "I work in: {groups}",
        "no_groups": "nowhere yet",
        "server_group": "(set on the server)",
        "q_ai_provider": "🤖 Who will be my brain? Groq is free and fast, a good start.",
        "ai_off": "No AI (downloads only)",
        "q_ai_key": "🔑 Send the {title} API key. Get one: {url}\nI delete the message with the key right away.",
        "q_ai_model": "🧩 Which {title} model?",
        "q_ai_model_custom": "Type the model name as the provider spells it.",
        "other_model": "✏️ Another model",
        "testing": "⏳ Checking…",
        "test_ok": "✅ {title} answers ({seconds:.1f} s).",
        "test_fail": "❌ Did not work: {error}",
        "retry_key": "🔑 Another key", "retry_model": "🧩 Another model", "anyway": "Continue anyway",
        "q_vision_key": "👁 A separate free Google Gemini key, so I can see photos, GIFs and videos and talk in a "
                        "better voice? Get one: https://aistudio.google.com/apikey",
        "q_deep_key": "🧠 An NVIDIA key for a smart model on direct questions and videos (free, 6–15 s per answer, "
                      "chatter stays fast). Get one: https://build.nvidia.com",
        "q_persona_name": "🎭 What is my name in the chat? (I answer to it)",
        "q_persona_kind": "📝 My character: how I talk, what I like, what I never do. Where do I get it from?",
        "persona_text_btn": "I'll type it", "persona_doc_btn": "A Google Doc link",
        "q_persona_text": "Send the character in one message or as a .txt file.",
        "q_persona_doc": "Send a Google Doc link (sharing: “anyone with the link can view”).",
        "persona_read": "✅ Read the character ({chars} characters).",
        "persona_fail": "❌ Cannot read the document: {error}. Check link sharing.",
        "q_voice": "🎙 Answer with voice notes now and then?",
        "q_nsfw": "🔞 Check video frames with AI and blur nudity? (the platforms' own 18+ marks always apply)",
        "nsfw_auto": "Auto (when there is a separate vision key)", "on": "Yes", "off": "No",
        "q_status": "🟢 Show “Online” / “Resting” in the bot's profile?",
        "q_rights": "🛡 Who in a group may pause the bot, turn NSFW blur on and so on?",
        "rights_all": "Everyone", "rights_admins": "Admins only",
        "q_commands": "📋 Show command hints when someone types “/” in a chat?",
        "bad_text": "That doesn't look like what I asked. Try again or press “Skip”.",
    },
}

LANGUAGES = (("uk", "🇺🇦 Українська"), ("en", "🇬🇧 English"), ("ru", "Русский"), ("ar", "العربية"),
             ("in", "हिन्दी"), ("zh", "中文"), ("ja", "日本語"))

PROVIDERS = {
    "groq": {"title": "Groq", "provider": "openai", "base": "https://api.groq.com/openai/v1",
             "model": "qwen/qwen3.8-27b", "fallback": "openai/gpt-oss-120b", "url": "https://console.groq.com/keys"},
    "gemini": {"title": "Google Gemini", "provider": "openai",
               "base": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "gemini-flash-latest",
               "url": "https://aistudio.google.com/apikey"},
    "nvidia": {"title": "NVIDIA", "provider": "openai", "base": "https://integrate.api.nvidia.com/v1",
               "model": "nvidia/nemotron-3-ultra-550b-a55b", "url": "https://build.nvidia.com"},
    "openrouter": {"title": "OpenRouter", "provider": "openai", "base": "https://openrouter.ai/api/v1",
                   "model": None, "url": "https://openrouter.ai/keys"},
    "openai": {"title": "OpenAI", "provider": "openai", "base": "", "model": None,
               "url": "https://platform.openai.com/api-keys"},
    "anthropic": {"title": "Anthropic Claude", "provider": "anthropic", "base": "", "model": "claude-sonnet-5-5",
                  "url": "https://console.anthropic.com/settings/keys"},
}
DEEP_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
VISION_TEST_MODEL = "gemini-flash-lite-latest"

SECTIONS = (
    ("lang", ("lang",)),
    ("groups", ("groups",)),
    ("ai", ("ai_provider", "ai_key", "ai_model", "ai_test")),
    ("vision", ("vision_key",)),
    ("deep", ("deep_key",)),
    ("persona", ("persona_name", "persona_kind", "persona_text", "persona_doc")),
    ("voice", ("voice",)),
    ("nsfw", ("nsfw",)),
    ("status", ("status",)),
    ("rights", ("rights",)),
    ("commands", ("commands",)),
)
_SECTION_OF = {step: name for name, steps in SECTIONS for step in steps}
# steps answered with a message (the rest only with buttons)
_TEXT_STEPS = ("ai_key", "ai_model", "vision_key", "deep_key", "persona_name", "persona_text", "persona_doc")

_sessions = {}   # user id -> {"queue": [...], "step": str, "temp": {}, "changed": [keys]}
_lock = threading.RLock()
_claim = {"code": None, "hinted": 0.0}


def _lang() -> str:
    code = str(getattr(Config, "DEFAULT_LANGUAGE", None) or "en").strip().lower()[:2]
    code = "uk" if code == "ua" else code
    return code if code in T else "en"


def _t(key, **kw) -> str:
    text = T[_lang()].get(key) or T["en"].get(key, key)
    return text.format(**kw) if kw else text


def _cb(*parts) -> str:
    return "su|" + "|".join(str(p) for p in parts)


def _is_admin(user_id) -> bool:
    return bool(user_id) and int(user_id) in bot_settings.owners()


def _ai_on() -> bool:
    value = getattr(Config, "AI_ENABLED", True)
    return str(value).strip().lower() not in ("0", "false", "no", "off") and bool(value)


def _provider_key() -> str:
    """Which preset matches the current AI settings."""
    base = str(getattr(Config, "AI_BASE_URL", "") or "")
    if str(getattr(Config, "AI_PROVIDER", "") or "").lower() in ("anthropic", "claude"):
        return "anthropic"
    for key, preset in PROVIDERS.items():
        if preset["base"] and preset["base"].rstrip("/") == base.rstrip("/"):
            return key
    return "openai" if getattr(Config, "AI_PROVIDER", None) else ""


# ---------------------------------------------------------------------------
# Ownership: a one-time code in the log when nobody owns the bot
# ---------------------------------------------------------------------------

def needs_owner() -> bool:
    return not bot_settings.owners()


def announce_claim_code():
    """At start, when no owner is set: the code that makes the sender of "/setup <code>" the owner."""
    if not needs_owner():
        return None
    _claim["code"] = secrets.token_hex(3)
    line = f"[SETUP] No owner yet: send  /setup {_claim['code']}  to the bot in a private chat to become its owner"
    logger.warning(line)
    print(f"🔑 {line}")
    return _claim["code"]


# ---------------------------------------------------------------------------
# The steps
# ---------------------------------------------------------------------------

def _value_line(*keys) -> str:
    shown = [bot_settings.mask(k, getattr(Config, k, None)) for k in keys]
    shown = [s for s in shown if s != "—"]
    return ("\n" + _t("now", value=", ".join(shown))) if shown else ""


def _choice(rows, step, keep=True):
    buttons = [[Btn(label, callback_data=_cb("v", step, value)) for value, label in row] for row in rows]
    tail = [Btn(_t("skip"), callback_data=_cb("skip", step))]
    buttons.append(tail)
    buttons.append([Btn(_t("exit"), callback_data=_cb("exit"))])
    return InlineKeyboardMarkup(buttons)


def _text_kb(step, extra=()):
    rows = [list(extra)] if extra else []
    rows.append([Btn(_t("skip"), callback_data=_cb("skip", step))])
    rows.append([Btn(_t("exit"), callback_data=_cb("exit"))])
    return InlineKeyboardMarkup(rows)


def _groups_text(app) -> str:
    configured = [g for g in (getattr(Config, "ALLOWED_GROUP", None) or [])
                  if isinstance(g, int) and g < 0 and g not in bot_settings.PLACEHOLDER_GROUPS]
    if not configured:
        return _t("no_groups")
    mine = bot_settings.get("ALLOWED_GROUP") or []
    names = []
    for gid in configured:
        try:
            title = app.get_chat(gid).title
        except Exception:
            title = str(gid)
        names.append(f"«{title}»" + ("" if gid in mine else f" {_t('server_group')}"))
    return ", ".join(names)


def _question(app, uid, step):
    """(text, keyboard) for a step."""
    temp = _session(uid).get("temp", {})
    if step == "lang":
        rows = [LANGUAGES[i:i + 2] for i in range(0, len(LANGUAGES), 2)]
        return _t("q_lang") + _value_line("DEFAULT_LANGUAGE"), _choice(rows, step)
    if step == "groups":
        rows = [[Btn(_t("done"), callback_data=_cb("next"))], [Btn(_t("exit"), callback_data=_cb("exit"))]]
        for gid in bot_settings.get("ALLOWED_GROUP") or []:
            rows.insert(0, [Btn(f"❌ {gid}", callback_data=_cb("grp_rm", gid))])
        return _t("q_groups", groups=_groups_text(app)), InlineKeyboardMarkup(rows)
    if step == "ai_provider":
        rows = [[(k, p["title"]) for k, p in list(PROVIDERS.items())[i:i + 2]] for i in range(0, len(PROVIDERS), 2)]
        rows.append([("off", _t("ai_off"))])
        return _t("q_ai_provider") + _value_line("AI_MODEL"), _choice(rows, step)
    if step == "ai_key":
        preset = PROVIDERS.get(temp.get("provider") or _provider_key(), PROVIDERS["openai"])
        return _t("q_ai_key", title=preset["title"], url=preset["url"]) + _value_line("AI_API_KEY"), _text_kb(step)
    if step == "ai_model":
        preset = PROVIDERS.get(temp.get("provider") or _provider_key(), PROVIDERS["openai"])
        rows = [[(preset["model"], preset["model"])]] if preset.get("model") else []
        text = _t("q_ai_model", title=preset["title"]) + _value_line("AI_MODEL")
        if not rows:
            text += "\n" + _t("q_ai_model_custom")
        return text, _choice(rows, step)
    if step == "vision_key":
        return _t("q_vision_key") + _value_line("GEMINI_API_KEY"), _text_kb(step)
    if step == "deep_key":
        return _t("q_deep_key") + _value_line("NVIDIA_API_KEY"), _text_kb(step)
    if step == "persona_name":
        return _t("q_persona_name") + _value_line("AI_PERSONA_NAME"), _text_kb(step)
    if step == "persona_kind":
        rows = [[("text", _t("persona_text_btn")), ("doc", _t("persona_doc_btn"))]]
        return _t("q_persona_kind"), _choice(rows, step)
    if step == "persona_text":
        return _t("q_persona_text"), _text_kb(step)
    if step == "persona_doc":
        return _t("q_persona_doc") + _value_line("AI_PERSONA_DOC"), _text_kb(step)
    if step == "voice":
        return _t("q_voice") + _value_line("AI_VOICE"), _choice([[("on", _t("on")), ("off", _t("off"))]], step)
    if step == "nsfw":
        rows = [[("auto", _t("nsfw_auto"))], [("on", _t("on")), ("off", _t("off"))]]
        return _t("q_nsfw") + _value_line("NSFW_AI"), _choice(rows, step)
    if step == "status":
        return _t("q_status") + _value_line("BOT_STATUS"), _choice([[("on", _t("on")), ("off", _t("off"))]], step)
    if step == "rights":
        rows = [[("all", _t("rights_all")), ("admins", _t("rights_admins"))]]
        return _t("q_rights") + _value_line("GROUP_SETTINGS_BY"), _choice(rows, step)
    if step == "commands":
        return _t("q_commands") + _value_line("BOT_COMMANDS"), _choice([[("on", _t("on")), ("off", _t("off"))]], step)
    return "?", None


def _skipped(uid, step) -> bool:
    temp = _session(uid).get("temp", {})
    provider = temp.get("provider") or _provider_key()
    if step in ("ai_key", "ai_model", "ai_test", "vision_key", "vision_test", "deep_key", "deep_test", "persona_name",
                "persona_kind", "persona_text", "persona_doc", "voice") and (temp.get("provider") == "off" or not _ai_on()):
        return True
    if step in ("vision_key", "vision_test") and provider == "gemini":
        return True  # the main model already sees pictures
    if step in ("deep_key", "deep_test") and provider == "nvidia":
        return True
    if step == "persona_text" and temp.get("persona") != "text":
        return True
    if step == "persona_doc" and temp.get("persona") != "doc":
        return True
    return False


# ---------------------------------------------------------------------------
# Session flow
# ---------------------------------------------------------------------------

def _session(uid) -> dict:
    with _lock:
        return _sessions.get(uid) or {}


def awaiting_text(message) -> bool:
    """A private message that answers the current question."""
    user = getattr(message, "from_user", None)
    if user is None:
        return False
    with _lock:
        session = _sessions.get(user.id)
        return bool(session) and session.get("step") in _TEXT_STEPS


def _begin(app, uid, steps):
    with _lock:
        _sessions[uid] = {"queue": list(steps), "step": None, "temp": {}, "changed": []}
    _next(app, uid)


_TESTS = {"ai_test": "main", "vision_test": "vision", "deep_test": "deep"}


def _next(app, uid):
    """Ask the next question (or run the next check); the summary when nothing is left."""
    while True:
        with _lock:
            session = _sessions.get(uid)
            if not session:
                return
            if not session["queue"]:
                break
            step = session["queue"].pop(0)
        if _skipped(uid, step):
            continue
        with _lock:
            session["step"] = step
        if step in _TESTS:
            _run_test(app, uid, _TESTS[step])
            return
        text, kb = _question(app, uid, step)
        app.send_message(uid, text, reply_markup=kb, disable_web_page_preview=True)
        return
    _finish(app, uid)


def _finish(app, uid):
    with _lock:
        session = _sessions.pop(uid, None) or {}
    bot_settings.set("SETUP_DONE", True)
    changed = [k for k in dict.fromkeys(session.get("changed", []))]
    summary = "\n".join(f"• {k}: {bot_settings.mask(k, bot_settings.get(k))}" for k in changed) or _t("nothing")
    app.send_message(uid, _t("finish", summary=summary), disable_web_page_preview=True)


def _store(uid, key, value):
    bot_settings.set(key, value)
    with _lock:
        session = _sessions.get(uid)
        if session is not None:
            session["changed"].append(key)


def _push_front(uid, *steps):
    with _lock:
        session = _sessions.get(uid)
        if session is not None:
            session["queue"][:0] = list(steps)


# ---------------------------------------------------------------------------
# Checks: does the model answer, can the document be read
# ---------------------------------------------------------------------------

def _ask_model(provider, base, key, model, timeout=60.0):
    from HELPERS.lazy_pip import need
    if provider == "anthropic":
        need("anthropic")
        import anthropic
        client = anthropic.Anthropic(api_key=key, timeout=timeout, max_retries=0)
        client.messages.create(model=model, max_tokens=20, messages=[{"role": "user", "content": "ping"}])
        return
    need("openai")
    from openai import OpenAI
    client = OpenAI(api_key=key, base_url=base or None, timeout=timeout, max_retries=0)
    client.chat.completions.create(model=model, max_tokens=200, messages=[{"role": "user", "content": "Say OK"}])


def _short_error(e) -> str:
    text = str(getattr(e, "message", None) or e).splitlines()[0]
    text = re.sub(r"(sk-|gsk_|nvapi-|AIza)[A-Za-z0-9_\-]{6,}", r"\1…", text)  # never echo a key
    return text[:200]


def _run_test(app, uid, what):
    """Ask the chosen model one tiny question in the background and tell the owner how it went."""
    if what == "main":
        provider = str(getattr(Config, "AI_PROVIDER", "") or "openai").lower()
        provider = "anthropic" if provider in ("anthropic", "claude") else "openai"
        base, key, model = getattr(Config, "AI_BASE_URL", ""), getattr(Config, "AI_API_KEY", ""), getattr(Config, "AI_MODEL", "")
        title = model
    elif what == "vision":
        provider, base, key, model = "openai", PROVIDERS["gemini"]["base"], getattr(Config, "GEMINI_API_KEY", ""), VISION_TEST_MODEL
        title = "Gemini"
    else:
        provider, base, key, model = "openai", PROVIDERS["nvidia"]["base"], getattr(Config, "NVIDIA_API_KEY", ""), \
            getattr(Config, "AI_DEEP_MODEL", None) or DEEP_MODEL
        title = model
    note = app.send_message(uid, _t("testing"))

    def work():
        started = time.time()
        try:
            _ask_model(provider, base, key, model)
            text, kb = _t("test_ok", title=title, seconds=time.time() - started), None
        except Exception as e:
            text = _t("test_fail", error=_short_error(e))
            retry = {"main": ("ai_key", "ai_model"), "vision": ("vision_key",), "deep": ("deep_key",)}[what]
            row = [Btn(_t("retry_key"), callback_data=_cb("retry", retry[0]))]
            if what == "main":
                row.append(Btn(_t("retry_model"), callback_data=_cb("retry", retry[1])))
            kb = InlineKeyboardMarkup([row, [Btn(_t("anyway"), callback_data=_cb("next"))]])
        try:
            note.edit_text(text, reply_markup=kb)
        except Exception:
            app.send_message(uid, text, reply_markup=kb)
        if kb is None:
            _next(app, uid)

    threading.Thread(target=work, daemon=True, name="setup-test").start()


def _check_persona(app, uid):
    from HELPERS import persona_store
    try:
        text, source = persona_store._read_source()
        if not text or source in (None, "file"):
            raise ValueError("empty")
        app.send_message(uid, _t("persona_read", chars=len(text)))
    except Exception as e:
        app.send_message(uid, _t("persona_fail", error=_short_error(e)))


# ---------------------------------------------------------------------------
# Answers
# ---------------------------------------------------------------------------

def _answer_choice(app, uid, step, value):
    """A button answer. Returns the label to show, or None for an unknown step."""
    temp = _sessions.get(uid, {}).setdefault("temp", {})
    if step == "lang":
        _store(uid, "DEFAULT_LANGUAGE", value)
        return dict(LANGUAGES).get(value, value)
    if step == "ai_provider":
        temp["provider"] = value
        if value == "off":
            _store(uid, "AI_ENABLED", False)
            return _t("ai_off")
        # nothing is changed until the key comes: a skipped key must not leave a provider without one
        return PROVIDERS[value]["title"]
    if step == "ai_model":
        _store(uid, "AI_MODEL", value)
        return value
    if step == "persona_kind":
        temp["persona"] = value
        return _t("persona_text_btn") if value == "text" else _t("persona_doc_btn")
    if step in ("voice", "status", "commands", "nsfw", "rights"):
        key = {"voice": "AI_VOICE", "status": "BOT_STATUS", "commands": "BOT_COMMANDS", "nsfw": "NSFW_AI",
               "rights": "GROUP_SETTINGS_BY"}[step]
        _store(uid, key, value)
        if step == "status":
            from HELPERS import presence
            threading.Thread(target=(presence.online if value == "on" else presence.clear), args=(app,),
                             daemon=True).start()
        if step == "commands":
            threading.Thread(target=apply_commands, args=(app,), daemon=True).start()
        labels = {"on": _t("on"), "off": _t("off"), "auto": _t("nsfw_auto"), "all": _t("rights_all"),
                  "admins": _t("rights_admins")}
        return labels.get(value, value)
    return None


def _commit_provider(uid):
    """The provider chosen in this run, stored together with its key (never without one)."""
    chosen = _session(uid).get("temp", {}).get("provider")
    preset = PROVIDERS.get(chosen)
    if not preset:
        return
    _store(uid, "AI_ENABLED", True)
    _store(uid, "AI_PROVIDER", preset["provider"])
    _store(uid, "AI_BASE_URL", preset["base"])
    _store(uid, "AI_FALLBACK_MODEL", preset.get("fallback") or "")
    if preset.get("model"):
        _store(uid, "AI_MODEL", preset["model"])


def _answer_text(app, uid, step, message):
    """A message answer. Returns True when it was accepted."""
    text = (getattr(message, "text", None) or getattr(message, "caption", None) or "").strip()
    if step in ("ai_key", "vision_key", "deep_key"):
        try:
            message.delete()  # the key must not stay in the chat
        except Exception:
            pass
        if not re.fullmatch(r"[A-Za-z0-9_\-\.:]{16,300}", text):
            return False
        key = {"ai_key": "AI_API_KEY", "vision_key": "GEMINI_API_KEY", "deep_key": "NVIDIA_API_KEY"}[step]
        if step == "ai_key":
            _commit_provider(uid)
        _store(uid, key, text)
        if step == "deep_key" and not getattr(Config, "AI_DEEP_MODEL", None):
            _store(uid, "AI_DEEP_MODEL", DEEP_MODEL)
        app.send_message(uid, _t("saved", title=key, value=bot_settings.mask(key, text)))
        if step == "vision_key":
            _push_front(uid, "vision_test")
        elif step == "deep_key":
            _push_front(uid, "deep_test")
        return True
    if step == "ai_model":
        if not re.fullmatch(r"[\w\-\.:/@]{2,120}", text):
            return False
        _store(uid, "AI_MODEL", text)
        return True
    if step == "persona_name":
        if not 1 <= len(text) <= 60:
            return False
        _store(uid, "AI_PERSONA_NAME", text)
        return True
    if step == "persona_text":
        document = getattr(message, "document", None)
        if document is not None and str(getattr(document, "file_name", "")).lower().endswith(".txt"):
            try:
                path = message.download(in_memory=True)
                text = bytes(path.getbuffer()).decode("utf-8-sig", errors="replace").strip()
            except Exception:
                return False
        if len(text) < 20:
            return False
        _store(uid, "AI_PERSONA_TEXT", text[:20000])
        _check_persona(app, uid)
        return True
    if step == "persona_doc":
        if "docs.google.com/document/" not in text:
            return False
        _store(uid, "AI_PERSONA_DOC", text)
        _store(uid, "AI_PERSONA_TEXT", "")  # the document wins over an older typed text
        _check_persona(app, uid)
        return True
    return False


# ---------------------------------------------------------------------------
# Telegram handlers
# ---------------------------------------------------------------------------

def _menu(app, uid):
    rows, row = [], []
    for name, _ in SECTIONS:
        row.append(Btn(_t(f"s_{name}"), callback_data=_cb("sec", name)))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([Btn(_t("all"), callback_data=_cb("all"))])
    rows.append([Btn(_t("reset"), callback_data=_cb("reset")), Btn(_t("exit"), callback_data=_cb("exit"))])
    app.send_message(uid, _t("menu"), reply_markup=InlineKeyboardMarkup(rows))


def _all_steps():
    return [step for _, steps in SECTIONS for step in steps]


def setup_command(app, message):
    """/setup in a private chat: the wizard (or the menu when it was done before); with a code: claim."""
    user = getattr(message, "from_user", None)
    if user is None:
        message.stop_propagation()
    uid = user.id
    parts = (message.text or "").split()
    if needs_owner():
        code = parts[1] if len(parts) > 1 else ""
        if _claim["code"] and secrets.compare_digest(code, _claim["code"]):
            _claim["code"] = None
            bot_settings.set("ADMIN", [uid])
            logger.info(f"[SETUP] the bot has an owner now: {uid}")
            app.send_message(uid, _t("claim_ok"))
            _begin(app, uid, _all_steps())
        elif time.time() - _claim["hinted"] > 30:
            _claim["hinted"] = time.time()
            app.send_message(uid, _t("claim_hint"))
        message.stop_propagation()
    if not _is_admin(uid):
        message.stop_propagation()  # hidden for everyone else
    bot_settings.set("SETUP_SEEN", True)
    if bot_settings.get("SETUP_DONE"):
        _menu(app, uid)
    else:
        _begin(app, uid, _all_steps())
    message.stop_propagation()


def group_setup_command(app, message):
    """/setup in a group by one of the bot's admins: serve this group."""
    user = getattr(message, "from_user", None)
    if user is None or not _is_admin(user.id):
        message.stop_propagation()
    chat = message.chat
    try:
        message.delete()
    except Exception:
        pass
    if chat.id in (getattr(Config, "ALLOWED_GROUP", None) or []):
        app.send_message(chat.id, _t("group_known"))
    else:
        bot_settings.add_to_list("ALLOWED_GROUP", chat.id)
        logger.info(f"[SETUP] group {chat.id} added")
        app.send_message(chat.id, _t("group_added"))
        try:
            app.send_message(user.id, _t("group_dm", title=chat.title or chat.id))
        except Exception:
            pass
    message.stop_propagation()


def text_answer(app, message):
    uid = message.from_user.id
    step = _session(uid).get("step")
    if _answer_text(app, uid, step, message):
        _next(app, uid)
    else:
        text, kb = _question(app, uid, step)
        app.send_message(uid, _t("bad_text") + "\n\n" + text, reply_markup=kb, disable_web_page_preview=True)
    message.stop_propagation()


def first_contact(app, message):
    """The owner writes in private for the first time: offer the setup once (the message goes on as usual)."""
    user = getattr(message, "from_user", None)
    if user is None or not _is_admin(user.id) or bot_settings.get("SETUP_SEEN") or bot_settings.get("SETUP_DONE"):
        return
    if (message.text or "").startswith("/setup"):
        return
    offer(app, user.id)


def offer(app, uid) -> bool:
    kb = InlineKeyboardMarkup([[Btn(_t("start"), callback_data=_cb("start")),
                                Btn(_t("later"), callback_data=_cb("later"))]])
    try:
        app.send_message(uid, _t("offer"), reply_markup=kb)
    except Exception as e:
        logger.info(f"[SETUP] could not offer the setup to {uid}: {e}")
        return False
    bot_settings.set("SETUP_SEEN", True)
    logger.info(f"[SETUP] offered the setup to {uid}")
    return True


def offer_on_start(app):
    """At start: when the owner is known and has never seen the setup, offer it in private."""
    if bot_settings.get("SETUP_SEEN") or bot_settings.get("SETUP_DONE"):
        return
    owners = bot_settings.owners()
    if owners:
        offer(app, owners[0])


def callback(app, query):
    uid = query.from_user.id
    if not _is_admin(uid):
        query.answer()
        return
    parts = query.data.split("|")
    action = parts[1] if len(parts) > 1 else ""
    try:
        query.answer()
    except Exception:
        pass

    def close(label=None):
        try:
            text = query.message.text or ""
            query.message.edit_text(text + (f"\n\n➡️ {label}" if label else ""), reply_markup=None,
                                    disable_web_page_preview=True)
        except Exception:
            pass

    if action == "start":
        close()
        _begin(app, uid, _all_steps())
    elif action == "later":
        close()
        app.send_message(uid, _t("later_ok"))
    elif action == "exit":
        close()
        with _lock:
            _sessions.pop(uid, None)
        app.send_message(uid, _t("exit_ok"))
    elif action == "all":
        close()
        _begin(app, uid, _all_steps())
    elif action == "sec" and len(parts) > 2:
        close()
        steps = dict(SECTIONS).get(parts[2], ())
        _begin(app, uid, steps)
    elif action == "reset":
        kb = InlineKeyboardMarkup([[Btn(_t("reset_yes"), callback_data=_cb("reset_ok")),
                                    Btn(_t("exit"), callback_data=_cb("exit"))]])
        app.send_message(uid, _t("reset_ask"), reply_markup=kb)
    elif action == "reset_ok":
        close()
        keep = {k: bot_settings.get(k) for k in ("ADMIN",)}  # the owner stays the owner
        bot_settings.clear_all()
        for k, v in keep.items():
            if v:
                bot_settings.set(k, v)
        app.send_message(uid, _t("reset_ok"))
    elif action == "v" and len(parts) > 3:
        step, value = parts[2], parts[3]
        if _session(uid).get("step") != step:
            return
        label = _answer_choice(app, uid, step, value)
        close(label)
        _next(app, uid)
    elif action == "skip" and len(parts) > 2:
        if _session(uid).get("step") != parts[2]:
            return
        close(_t("skip"))
        if parts[2] == "ai_key":
            temp = _sessions.get(uid, {}).get("temp", {})
            if temp.get("provider") and temp.get("provider") != _provider_key():
                # no key for the new provider: everything stays as it was
                temp["provider"] = None
                with _lock:
                    session = _sessions.get(uid)
                    if session:
                        session["queue"] = [s for s in session["queue"] if s not in ("ai_model", "ai_test")]
        _next(app, uid)
    elif action == "next":
        close()
        _next(app, uid)
    elif action == "retry" and len(parts) > 2:
        close()
        _push_front(uid, parts[2], "ai_test" if parts[2] in ("ai_key", "ai_model") else
                    {"vision_key": "vision_test", "deep_key": "deep_test"}.get(parts[2], "ai_test"))
        with _lock:
            if uid in _sessions:
                _sessions[uid]["step"] = None
        _next(app, uid)
    elif action == "grp_rm" and len(parts) > 2:
        try:
            bot_settings.remove_from_list("ALLOWED_GROUP", int(parts[2]))
        except ValueError:
            pass
        close()
        if _session(uid).get("step") == "groups":
            text, kb = _question(app, uid, "groups")
            app.send_message(uid, text, reply_markup=kb)


def apply_commands(app):
    """BOT_COMMANDS=on: the command hints Telegram shows on "/" come from TXT/commands.txt."""
    on = str(getattr(Config, "BOT_COMMANDS", None) or "").strip().lower()
    try:
        if on in ("on", "1", "true", "yes"):
            from pyrogram.types import BotCommand
            commands = []
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "TXT", "commands.txt")
            with open(path, encoding="utf-8") as f:
                for line in f:
                    name, sep, description = line.strip().partition(" - ")
                    if sep and re.fullmatch(r"[a-z0-9_]{1,32}", name.strip()):
                        commands.append(BotCommand(name.strip(), description.strip()[:256]))
            app.set_bot_commands(commands[:100])
            logger.info(f"[SETUP] {len(commands[:100])} command hints set")
        elif on in ("off", "0", "false", "no"):
            app.delete_bot_commands()
            logger.info("[SETUP] command hints removed")
    except Exception as e:
        logger.warning(f"[SETUP] command hints not updated: {e}")


def register(app):
    """Hook the wizard into the bot (before every other handler)."""
    app.on_message(filters.private & filters.command("setup"), group=-3)(setup_command)
    app.on_message(filters.group & filters.command("setup"), group=-3)(group_setup_command)
    app.on_message(filters.private & (filters.text | filters.document) & filters.create(
        lambda _, __, m: awaiting_text(m)), group=-3)(text_answer)
    app.on_message(filters.private & filters.incoming, group=-4)(first_contact)
    # gap recovery after a restart hands the bot its own private messages back: nothing to do with them
    app.on_message(filters.private & filters.me, group=-5)(lambda _, m: m.stop_propagation())
    app.on_callback_query(filters.regex(r"^su\|"), group=-3)(callback)
