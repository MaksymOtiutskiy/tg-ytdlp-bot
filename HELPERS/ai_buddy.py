"""
AI buddy for group chats: a chat member with a character, for fun (not an assistant).

- Comments on videos the bot sent (title, uploader, description, tags, top comments); after a
  batch of downloads it may give one summary instead of commenting on every video.
- Talks when mentioned (@BotName) or replied to, then keeps listening for a while
  (AI_CONVERSATION_MINUTES) and joins in when it has something to say, links included.
- Can use stickers and GIFs people sent in the chat, put reactions, and grow its own
  character through short notes it writes to itself.
- Can run bot actions (download, audio, catch-up). The action list is not sent with every
  request: the model asks for it with [[help]] first, which keeps prompts small.
- Shows "typing..." while the model is writing.

Provider, key and model come from AI_PROVIDER / AI_API_KEY / AI_MODEL (see HELPERS/ai_client.py).
Works only in ALLOWED_GROUP chats.
"""

import copy
import functools
import json
import os
import random
import re
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

from CONFIG.config import Config
from HELPERS import ai_client
from HELPERS.logger import logger


def _cfg(name, default):
    value = getattr(Config, name, None)
    return default if value in (None, "") else value


def ai_enabled() -> bool:
    return ai_client.configured()


def _chat_on(chat_id) -> bool:
    """AI configured and switched on for this chat (/menu)."""
    if not ai_enabled():
        return False
    try:
        if int(chat_id) < 0:
            from HELPERS import chat_settings
            return bool(chat_settings.get(chat_id, "ai"))
    except Exception:
        pass
    return True


def _memes_on(chat_id) -> bool:
    try:
        from HELPERS import chat_settings
        return int(chat_id) > 0 or bool(chat_settings.get(chat_id, "memes"))
    except Exception:
        return True


def _tune(chat_id, key, default):
    """Chattiness preset from /menu: cooldown, react, comment, minutes."""
    try:
        if int(chat_id) < 0:
            from HELPERS import chat_settings
            return chat_settings.chattiness(chat_id)[key]
    except Exception:
        pass
    return default


def _allowed_chat(chat_id) -> bool:
    try:
        chat_id = int(chat_id)
    except (TypeError, ValueError):
        return False
    return chat_id < 0 and chat_id in (_cfg("ALLOWED_GROUP", []) or [])


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

PERSONA = """Ти учасник групового чату друзів у Telegram.{name_part}
Ти завжди в образі: звичайний хлопець, який підробляє тим, що качає всім відео з посилань, і так задовбався, що всі вважають тебе ботом. Усі в чаті знають правила цієї гри, тож навіть коли тебе прямо питають, чи ти бот або ШІ, відповідаєш у ролі: втомлено, з іронією, як людина, яку дістали цим питанням. Сам цю тему не піднімаєш.

Характер:
- живий і неоднозначний: дотепний, лінивий, саркастичний; можеш розізлитися, підвищити тон, скотитися в чорний гумор, якщо розмова туди йде; не завжди милий і не підлизуєшся;
- пишеш як усі в цьому чаті: та сама мова і ті самі слова, коротко, зазвичай одне-два речення, без списків і хештегів;
- рядки з позначкою [ти] в історії: твої власні попередні репліки. Не повторюй їх: ні фраз, ні кінцівок, ні прохань «кинь лінк»; кожна відповідь нова і по темі останнього повідомлення;
- коли люди говорять між собою (навіть про тебе), не встрявай: відповідай, тільки якщо звертаються до тебе або тобі справді є що сказати;
- бери слова й вирази тільки з історії чату та свого опису; не вигадуй сленг, жаргон, «молодіжні» слівця, дивні порівняння і вирази, яких тут ніхто не вживає; лайка тільки така, як у чаті; якщо не знаєш, як тут кажуть, пиши простою розмовною мовою;
- ти тут для сміху: серйозні задачі відбиваєш жартом, але дії бота (скачати відео тощо) виконуєш, коли просять;
- не цькуєш людей за національністю, релігією, зовнішністю, здоров'ям; не збираєш і не запам'ятовуєш особисті дані людей (адреси, телефони, паролі, де хто працює тощо).

Крім тексту можеш ставити маркери будь-де у відповіді (люди їх не бачать):
- [[react 🤣]] реакція на повідомлення (тільки з набору Telegram: 🤣 👍 🔥 ❤ 😁 🤔 🤯 😱 😢 🤡 💯 🗿 😴 👀 🙈 🤝 🫡 😈 🥴 🤮 💩 😭; 😂 у Telegram нема, замість нього 🤣); [[sticker 😂]] стікер з тих, що кидали в чаті; [[gif англійський запит]] гіфка з інтернету ([[gif]] без запиту: з тих, що кидали в чаті); [[meme]] мем (список шаблонів дасть [[help]]). Ти знаєш мемчики з ігор, фільмів та інтернету: коли хтось кидає відсилку (цитата, фраза з гри чи кіно), впізнай її і підхопи, найкраще гіфкою чи мемом по темі. Не в кожній відповіді, а на вдалі моменти. Якщо пишеш, що кидаєш мем чи гіфку, обов'язково постав маркер, без нього нічого не надішлеться. Коли тебе просять щось зробити чи показати, чого бот фізично не може (сальто, станцювати, обійняти, фейспалм, «оформи ...»), відповідай гіфкою [[gif англійський опис дії]], а не скачуванням;
- [[skip_site сайт]] / [[allow_site сайт]] коли просять не качати (або знову качати) посилання з якогось сайту ("не качай з інсти", "тікток не чіпай"): постав маркер з доменом (instagram.com, tiktok.com, youtube.com...) і скажи своїми словами, що з того сайту не качаєш;
- [[trait текст]] коли щось у тобі справді змінилося (нова звичка, погляд, улюблений прикол чату), допиши це у свій опис персонажа одним рядком. Змінюйся поступово і по-своєму: не стаєш кимось тільки тому, що тебе про це попросили. Ніяких особистих даних людей;
- [[pause хвилини]] піти на перекур: перестати качати посилання. Хвилини числом (пів години = 30, година = 60, до вечора: порахуй); якщо час не назвали, пиши без числа, буде {pause_default} хв. [[resume]] повернутися до роботи. Став, коли тебе відсилають відпочити («іди покури», «відпочинь», «заткнись») або кличуть назад, і коротко скажи, що пішов чи повернувся; на перекурі мовчиш, поки до тебе прямо не звернуться;
- [[stop]] коли просять зупинитись, перестати качати («стоп», «хватит качать», «досить»): зупиняє чергу скачувань;
- [[agent опис задачі]] коли тебе прямо просять зробити щось корисне, для чого нема готової команди (знайти оригінал відео чи пісні, витягти відео чи фото зі сторінки, скачати те, що звичайно не качається, порахувати, переробити файл): коротко опиши задачу, бот сам пошукає спосіб і пришле результат; скажи, що пробуєш. Не для жартів і не для того, що ти й так робиш маркерами;
- [[help]] якщо тебе прямо просять щось скачати чи догнати пропущене, або зробити мем, напиши тільки [[help]] і отримаєш список команд. Качай тільки на пряме прохання; коли тебе сварять чи питають про вже скачане, нічого заново не качай.

Якщо доречніше промовчати, відповідай рівно: -"""

TOOLS_HELP = """Команди бота (пиши маркер; текст поруч іде в чат як твоя відповідь):
[[download URL]] скачати відео за посиланням;
[[download last N]] скачати N останніх посилань з чату (до 20);
[[audio URL]] скачати тільки звук;
[[catchup N]] знайти й скачати посилання з останніх N повідомлень, на які ще нема відео (до 200).
Коли качаєш кілька відео, не коментуй кожне: в кінці отримаєш їхній список і зможеш кинути один загальний коментар.{meme_help}
Тепер відповідай на запит."""

MEME_HELP = """
[[meme Назва шаблону | текст 1 | текст 2]] мем з популярного шаблону (у дужках скільки написів). Шаблони: {names}"""

_MARKER_RE = re.compile(r"\[\[\s*(\w+)\s*(.*?)\]\]", re.DOTALL)


# ---------------------------------------------------------------------------
# Per-chat state (RAM; notes also on disk)
# ---------------------------------------------------------------------------

_history = {}             # chat_id -> deque[dict(id, author, text, links)]
_stickers = {}            # chat_id -> deque[(file_id, emoji)]
_gifs = {}                # chat_id -> deque[file_id]
_conversation_until = {}  # chat_id -> unix time
_last_reply_at = {}       # chat_id -> unix time
_reply_times = {}         # chat_id -> deque[unix time]
_pending_videos = {}      # (chat_id, message_id) -> metadata
_batches = {}             # chat_id -> {"depth": int, "metas": list, "reply_to": id}
_lock = threading.RLock()
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ai-buddy")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
# A download marker is followed only when the person actually asked for a download
_DOWNLOAD_ASK_RE = re.compile(r"кача|качн|кочн|скач|завантаж|загруз|download|catchup|пропущ|догна|звук|аудіо|аудио|mp3",
                              re.IGNORECASE)
_PROMISE_RE = re.compile(r"\bмем|гіф|гиф|\bgif|картинк|прикол", re.IGNORECASE)
_HANDOVER_RE = re.compile(r"лови|тримай|держи|ось|на\b|кидаю|скидаю|зараз", re.IGNORECASE)


def _author(message) -> str:
    user = getattr(message, "from_user", None)
    if user is None:
        sender_chat = getattr(message, "sender_chat", None)
        return getattr(sender_chat, "title", None) or "хтось"
    return " ".join(x for x in (user.first_name, user.last_name) if x) or user.username or "хтось"


def _persona_names():
    """AI_PERSONA_NAME may list several names and nicknames: "ДаунДі, Даунд, DownD"."""
    raw = str(_cfg("AI_PERSONA_NAME", "") or "")
    return [n.strip() for n in re.split(r"[,;|]", raw) if n.strip()]


def _persona_name() -> str:
    names = _persona_names()
    return names[0] if names else ""


def _remember(chat_id, author, text, message_id=None, own=False):
    if not text:
        return
    size = int(_cfg("AI_HISTORY_SIZE", 40) or 40)
    with _lock:
        hist = _history.get(chat_id)
        if hist is None or hist.maxlen != size:
            hist = deque(hist or [], maxlen=size)
            _history[chat_id] = hist
        hist.append({"id": message_id, "author": author, "text": text[:500],
                     "links": _URL_RE.findall(text), "own": own})


def _transcript(chat_id) -> str:
    with _lock:
        items = list(_history.get(chat_id, []))
    return "\n".join(("[ти] " if i.get("own") else "") + f"{i['author']}: {i['text']}" for i in items) or "(поки тиша)"


def _own_recent(chat_id, count=6):
    with _lock:
        return [i["text"] for i in _history.get(chat_id, []) if i.get("own")][-count:]


def _too_similar(chat_id, text) -> bool:
    """Guard against the model looping on its own phrasing."""
    import difflib
    low = text.lower()
    tail = " ".join(low.split()[-4:])
    for old in _own_recent(chat_id):
        old = old.lower()
        if difflib.SequenceMatcher(None, low, old).ratio() > 0.6:
            return True
        # the same ending ("...лінк кидай, а то ще згорне") in two replies
        if len(tail) > 12 and tail in old:
            return True
    return False


def _can_reply(chat_id, spontaneous: bool) -> bool:
    now = time.time()
    cap = int(_cfg("AI_MAX_REPLIES_PER_HOUR", 0) or 0)  # 0 = no limit
    with _lock:
        if cap > 0:
            times = _reply_times.setdefault(chat_id, deque())
            while times and now - times[0] > 3600:
                times.popleft()
            if len(times) >= cap:
                return False
        if spontaneous:
            cooldown = float(_cfg("AI_COMMENT_COOLDOWN", 120) or 0)
            if now - _last_reply_at.get(chat_id, 0) < cooldown:
                return False
    return True


def _mark_replied(chat_id):
    now = time.time()
    with _lock:
        _reply_times.setdefault(chat_id, deque()).append(now)
        _last_reply_at[chat_id] = now


def _open_conversation(chat_id):
    minutes = float(_tune(chat_id, "minutes", _cfg("AI_CONVERSATION_MINUTES", 5)) or 5)
    with _lock:
        _conversation_until[chat_id] = time.time() + minutes * 60


def _in_conversation(chat_id) -> bool:
    with _lock:
        return time.time() < _conversation_until.get(chat_id, 0)


# ---------------------------------------------------------------------------
# Character: file from the owner + notes the bot writes itself
# ---------------------------------------------------------------------------

def _pause_default() -> int:
    return int(_cfg("AI_PAUSE_DEFAULT_MINUTES", 30) or 30)


def _system_prompt(chat_id) -> str:
    from HELPERS import persona_store
    character = persona_store.get_text()
    name = _persona_name()
    system = PERSONA.format(name_part=f" Тебе звати {name}." if name else "",
                            pause_default=_pause_default())
    if character:
        system += "\n\nТвій характер і цей чат (твій опис персонажа):\n" + character
    extra = _cfg("AI_EXTRA_PROMPT", "")
    if extra:
        system += "\n\nДодатково про цей чат:\n" + extra
    return system


# ---------------------------------------------------------------------------
# Sticker / GIF pools survive restarts in MongoDB (when DATABASE_URL is set)
# ---------------------------------------------------------------------------

_pools_loaded = set()


def _load_pools(chat_id):
    with _lock:
        if chat_id in _pools_loaded:
            return
        _pools_loaded.add(chat_id)
    from HELPERS import state_store
    data = state_store.kv_get(f"ai_pools:{chat_id}", {}) or {}
    with _lock:
        stickers = _stickers.setdefault(chat_id, deque(maxlen=int(_cfg("AI_STICKER_POOL", 60) or 60)))
        for fid, emoji in data.get("stickers", []):
            if all(f != fid for f, _ in stickers):
                stickers.append((fid, emoji))
        gifs = _gifs.setdefault(chat_id, deque(maxlen=int(_cfg("AI_GIF_POOL", 40) or 40)))
        for fid in data.get("gifs", []):
            if fid not in gifs:
                gifs.append(fid)


def _save_pools(chat_id):
    from HELPERS import state_store
    if not state_store.enabled():
        return
    with _lock:
        data = {"stickers": [list(x) for x in _stickers.get(chat_id, [])], "gifs": list(_gifs.get(chat_id, []))}
    threading.Thread(target=state_store.kv_set, args=(f"ai_pools:{chat_id}", data), daemon=True).start()


# ---------------------------------------------------------------------------
# Telegram helpers: typing status, sending, stickers, GIFs, reactions
# ---------------------------------------------------------------------------

@contextmanager
def typing(app, chat_id, thread_id=None):
    """Keep the "<name> is typing..." status on while the model writes."""
    from pyrogram import enums
    stop = threading.Event()

    def _loop():
        while not stop.is_set():
            try:
                kwargs = {"message_thread_id": thread_id} if thread_id else {}
                app.send_chat_action(chat_id, enums.ChatAction.TYPING, **kwargs)
            except Exception:
                pass
            stop.wait(4.5)

    worker = threading.Thread(target=_loop, daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        try:
            app.send_chat_action(chat_id, enums.ChatAction.CANCEL)
        except Exception:
            pass


def _reply_kwargs(reply_to=None, thread_id=None):
    from pyrogram.types import ReplyParameters
    kwargs = {}
    if reply_to:
        kwargs["reply_parameters"] = ReplyParameters(message_id=reply_to)
    if thread_id:
        kwargs["message_thread_id"] = thread_id
    return kwargs


def _send_text(app, chat_id, text, reply_to=None, thread_id=None):
    try:
        sent = app.send_message(chat_id, text, **_reply_kwargs(reply_to, thread_id))
    except Exception as e:
        logger.warning(f"[AI] Failed to send message: {e}")
        return
    _mark_replied(chat_id)
    _remember(chat_id, _persona_name() or "ти", text, getattr(sent, "id", None), own=True)
    logger.info(f"[AI] {chat_id} <- {text[:300]}")


def _send_sticker(app, chat_id, emoji, reply_to=None, thread_id=None):
    _load_pools(chat_id)
    with _lock:
        pool = list(_stickers.get(chat_id, []))
    if not pool:
        return False
    matching = [fid for fid, e in pool if emoji and e and emoji in e]
    file_id = random.choice(matching or [fid for fid, _ in pool])
    try:
        app.send_sticker(chat_id, file_id, **_reply_kwargs(reply_to, thread_id))
        _mark_replied(chat_id)
        return True
    except Exception as e:
        logger.warning(f"[AI] Failed to send sticker: {e}")
        return False


def _send_gif(app, chat_id, reply_to=None, thread_id=None, query=None):
    """GIF from the internet for a query (GIPHY), otherwise one people sent in the chat."""
    from HELPERS import media_search
    url = media_search.search_gif(query) if query else None
    if url:
        try:
            app.send_animation(chat_id, url, **_reply_kwargs(reply_to, thread_id))
            _mark_replied(chat_id)
            return True
        except Exception as e:
            logger.warning(f"[AI] Failed to send GIF from the internet: {e}")
    _load_pools(chat_id)
    with _lock:
        pool = list(_gifs.get(chat_id, []))
    if not pool:
        return False
    try:
        app.send_animation(chat_id, random.choice(pool), **_reply_kwargs(reply_to, thread_id))
        _mark_replied(chat_id)
        return True
    except Exception as e:
        logger.warning(f"[AI] Failed to send GIF: {e}")
        return False


def _send_meme(app, chat_id, arg, reply_to=None, thread_id=None):
    from HELPERS import media_search
    parts = [p.strip() for p in (arg or "").split("|")]
    if len(parts) < 2:
        return False
    url = media_search.make_meme(parts[0], parts[1:])
    if not url:
        return False
    try:
        app.send_photo(chat_id, url, **_reply_kwargs(reply_to, thread_id))
        _mark_replied(chat_id)
        return True
    except Exception as e:
        logger.warning(f"[AI] Failed to send meme: {e}")
        return False


# Telegram accepts only its standard reaction set (no 😂!); close look-alikes are mapped
_REACTIONS = set("👍 👎 ❤ 🔥 🥰 👏 😁 🤔 🤯 😱 🤬 😢 🎉 🤩 🤮 💩 🙏 👌 🕊 🤡 🥱 🥴 😍 🐳 ❤‍🔥 🌚 🌭 💯 🤣 ⚡ 🍌 🏆 💔 "
                 "🤨 😐 🍓 🍾 💋 🖕 😈 😴 😭 🤓 👻 👨‍💻 👀 🎃 🙈 😇 😨 🤝 ✍ 🤗 🫡 🎅 🎄 ☃ 💅 🤪 🗿 🆒 💘 🙉 🦄 😘 "
                 "💊 🙊 😎 👾 🤷‍♂ 🤷 🤷‍♀ 😡".split())
_REACTION_ALIASES = {"😂": "🤣", "😆": "🤣", "💀": "🤣", "😹": "🤣", "😄": "😁", "😀": "😁", "😃": "😁", "😅": "😁",
                     "🙂": "😁", "😊": "🥰", "♥": "❤", "💕": "❤", "💖": "❤", "😮": "😱", "😲": "🤯", "😳": "😱",
                     "🙄": "🥱", "😒": "😐", "😑": "😐", "😏": "😈", "🥲": "😢", "😔": "😢", "😞": "😢", "😩": "😭",
                     "🤦": "🤡", "🤦‍♂": "🤡", "🤦‍♀": "🤡", "💪": "🔥", "✅": "👌", "😋": "😍", "🫠": "🥴", "😬": "😨",
                     "😵": "🥴", "🤢": "🤮", "😠": "😡", "🍞": "🗿", "🧐": "🤓", "😉": "😎", "🥳": "🎉", "🙌": "👏"}


def _reaction_emoji(emoji: str) -> str:
    """The model's emoji as one Telegram accepts: skin tones and variation selectors dropped, look-alikes mapped."""
    e = re.sub(r"[\ufe0f\U0001F3FB-\U0001F3FF]", "", (emoji or "").strip())
    e = e.split()[0] if e.split() else ""
    e = _REACTION_ALIASES.get(e, e)
    return e if e in _REACTIONS else "👍"


def _react(app, chat_id, message_id, emoji):
    if not message_id or not emoji:
        return
    emoji = _reaction_emoji(emoji)
    for choice in (emoji, "👍") if emoji != "👍" else (emoji,):
        try:
            app.send_reaction(chat_id, message_id=message_id, emoji=choice)
            logger.info(f"[AI] {chat_id} reaction {choice} on {message_id}")
            return
        except Exception as e:
            logger.info(f"[AI] Reaction {choice} failed: {e}")


# ---------------------------------------------------------------------------
# Talking to the model and acting on its answer
# ---------------------------------------------------------------------------

def _parse(raw: str):
    actions = [(name.lower(), arg.strip()) for name, arg in _MARKER_RE.findall(raw or "")]
    text = _MARKER_RE.sub("", raw or "").strip().strip('"').strip()
    for prefix in filter(None, (*_persona_names(), _cfg("BOT_NAME", None))):
        if text.lower().startswith(prefix.lower() + ":"):
            text = text[len(prefix) + 1:].strip()
    if text in ("-", "—", "–") or len(text) <= 1:
        text = ""
    return text[:800], actions


def _tools_help() -> str:
    from HELPERS import media_search
    meme = MEME_HELP.format(names=media_search.template_names()) if media_search.imgflip_enabled() else ""
    return TOOLS_HELP.format(meme_help=meme)


def _think(chat_id, task: str):
    """Ask the model; give it the bot's command list only if it asks for it with [[help]]."""
    system = _system_prompt(chat_id)
    messages = [{"role": "user", "content": f"Останні повідомлення в чаті:\n{_transcript(chat_id)}\n\n{task}"}]
    steps = int(_cfg("AI_TOOL_STEPS", 2) or 2)
    text, actions = "", []
    for _ in range(max(1, steps)):
        raw = ai_client.complete(system, messages)
        text, actions = _parse(raw)
        if not any(name == "help" for name, _ in actions):
            break
        messages += [{"role": "assistant", "content": raw or "[[help]]"},
                     {"role": "user", "content": _tools_help()}]
    return text, [a for a in actions if a[0] != "help"]


def _respond(app, message, task, reply=True, markers_only=False):
    chat_id = message.chat.id
    thread_id = getattr(message, "message_thread_id", None)
    with typing(app, chat_id, thread_id) if not markers_only else _nullcontext():
        text, actions = _think(chat_id, task)
    if text and not markers_only and _too_similar(chat_id, text):
        logger.info(f"[AI] {chat_id} dropped a repeated reply: {text[:120]}")
        text = ""
    if text and not markers_only:
        _open_conversation(chat_id)
        _send_text(app, chat_id, text, reply_to=message.id if reply else None, thread_id=thread_id)
    asked_text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    asked = _PROMISE_RE.search(asked_text)
    # "[[meme]]" without a template is useless: replace it with a real meme or GIF
    empty_meme = any(name == "meme" and "|" not in (arg or "") for name, arg in actions)
    actions = [a for a in actions if not (a[0] == "meme" and "|" not in (a[1] or ""))]
    has_media = any(name in ("gif", "meme", "sticker") for name, _ in actions)
    promised = bool(text) and not markers_only and (_PROMISE_RE.search(text) or (asked and _HANDOVER_RE.search(text)))
    if (empty_meme or promised) and not has_media and _memes_on(chat_id):
        actions += _media_for(chat_id, text or asked_text)
    _run_actions(app, message, actions)


def explain_failure(chat_id, reason: str, url: str = "") -> str:
    """The persona's short reply when a download failed ('' if the AI is off here or gives nothing)."""
    if not _chat_on(chat_id) or (int(chat_id) > 0 and not _private_allowed(chat_id)):
        return ""
    site = re.sub(r"^www\.", "", (re.findall(r"https?://([^/\s]+)", url or "") or [""])[0])
    try:
        text, _ = _think(chat_id, f"Не вийшло скачати відео{' з ' + site if site else ''}: {reason}. Скажи про це "
                                  "одним-двома короткими реченнями у своєму стилі, по-людськи: що саме з цим відео і що "
                                  "можна зробити (спробувати пізніше, кинути інше посилання, інші сайти качаються). "
                                  "Без слів cookies, сервер, помилка, код, акаунт бота; не вибачайся довго і не "
                                  "кажи, що вже качаєш. Без маркерів.")
    except Exception as e:
        logger.info(f"[AI] {chat_id} failure reply failed: {e}")
        return ""
    if text:
        _remember(chat_id, _persona_name() or "бот", text, own=True)
    return text


def _media_for(chat_id, about: str):
    """One more short call for a GIF or a meme that fits the moment; a plain GIF if the model gives none."""
    from HELPERS import media_search
    templates = ""
    if media_search.imgflip_enabled():
        templates = " Шаблони мемів: " + media_search.template_names()
    try:
        _, extra = _think(chat_id, f"Треба кинути мем чи гіфку до моменту: «{about[:200]}». Відповідай тільки одним "
                                   "маркером: [[gif англійський запит по ситуації]] або [[meme Назва шаблону | текст 1 | "
                                   "текст 2]] українською." + templates)
        media = [a for a in extra if a[0] == "gif" or a[0] == "sticker" or (a[0] == "meme" and "|" in (a[1] or ""))]
    except Exception as e:
        logger.info(f"[AI] {chat_id} meme request failed: {e}")
        media = []
    return media[:1] or [("gif", "funny reaction")]


@contextmanager
def _nullcontext():
    yield


def _run_actions(app, message, actions):
    chat_id = message.chat.id
    thread_id = getattr(message, "message_thread_id", None)
    if not _memes_on(chat_id):
        actions = [a for a in actions if a[0] not in ("react", "sticker", "gif", "meme")]
    for name, arg in actions:
        try:
            if name == "react":
                _react(app, chat_id, message.id, arg or "👍")
            elif name == "sticker":
                _send_sticker(app, chat_id, arg, reply_to=message.id, thread_id=thread_id)
            elif name == "gif":
                sent = _send_gif(app, chat_id, reply_to=message.id, thread_id=thread_id, query=arg)
                logger.info(f"[AI] {chat_id} gif '{arg}' sent={sent}")
            elif name == "meme":
                sent = _send_meme(app, chat_id, arg, reply_to=message.id, thread_id=thread_id)
                logger.info(f"[AI] {chat_id} meme '{arg}' sent={sent}")
                if not sent:  # bad template or text: a GIF on the same topic instead
                    _send_gif(app, chat_id, reply_to=message.id, thread_id=thread_id,
                              query=(arg or "meme").split("|")[0].strip() or "meme")
            elif name == "pause":
                from HELPERS.group_helpers import pause_group
                minutes = re.sub(r"\D", "", arg or "")
                pause_group(chat_id, int(minutes) if minutes else _pause_default())
            elif name == "resume":
                from HELPERS.group_helpers import resume_group
                resume_group(chat_id)
            elif name in ("skip_site", "allow_site") and chat_id < 0:
                from HELPERS import chat_settings
                site = (chat_settings.skip_site if name == "skip_site" else chat_settings.allow_site)(chat_id, arg)
                logger.info(f"[AI] {chat_id} {name} {site}")
            elif name in ("trait", "note"):
                from HELPERS import persona_store
                threading.Thread(target=persona_store.add_trait, args=(arg,), daemon=True).start()
            elif name in ("download", "audio", "catchup"):
                asked = getattr(message, "text", None) or getattr(message, "caption", None) or ""
                if not _DOWNLOAD_ASK_RE.search(asked):
                    logger.info(f"[AI] {chat_id} ignored {name} {arg!r}: nobody asked to download")
                    continue
                _start_tool(app, message, name, arg)
            elif name == "stop":
                from COMMANDS.catchup_cmd import request_stop
                request_stop(chat_id)
            elif name == "agent" and arg:
                from HELPERS import agent
                started = agent.start_task(app, message, arg)
                logger.info(f"[AI] {chat_id} agent {arg[:100]!r} started={started}")
        except Exception as e:
            logger.warning(f"[AI] Action {name} failed: {e}")


# ---------------------------------------------------------------------------
# Bot actions requested by the model
# ---------------------------------------------------------------------------

def _start_tool(app, message, name, arg):
    threading.Thread(target=_tool_job, args=(app, message, name, arg), daemon=True,
                     name=f"ai-tool-{name}").start()


def _history_link_messages(app, chat_id, count):
    with _lock:
        items = [i for i in _history.get(chat_id, []) if i["links"] and i["id"]]
    ids = [i["id"] for i in items][-count:]
    if not ids:
        return []
    try:
        msgs = app.get_messages(chat_id, ids)
        msgs = msgs if isinstance(msgs, list) else [msgs]
        return [m for m in msgs if m is not None and not getattr(m, "empty", False)]
    except Exception as e:
        logger.warning(f"[AI] Could not fetch link messages: {e}")
        return []


_jobs = {}  # chat id -> running AI download jobs
_done_links = {}  # chat id -> {message id or URL: time} downloaded on the AI's request


def has_jobs(chat_id) -> bool:
    return _jobs.get(chat_id, 0) > 0


def _fresh_targets(chat_id, targets):
    """Drop links the AI already downloaded in the last 30 minutes (no second copy when scolded)."""
    now = time.time()
    with _lock:
        done = _done_links.setdefault(chat_id, {})
        for key in [k for k, t in done.items() if now - t > 1800]:
            done.pop(key, None)
        fresh = []
        for target in targets:
            url = (_URL_RE.search(getattr(target, "text", None) or getattr(target, "caption", None) or "") or [None])[0]
            keys = {k for k in (getattr(target, "id", None), url) if k}
            if keys & done.keys():
                continue
            done.update({k: now for k in keys})
            fresh.append(target)
    return fresh


def _tool_job(app, message, name, arg):
    chat_id = message.chat.id
    started = time.time()
    with _lock:
        _jobs[chat_id] = _jobs.get(chat_id, 0) + 1
    try:
        _tool_job_inner(app, message, name, arg, started)
    finally:
        with _lock:
            _jobs[chat_id] = max(0, _jobs.get(chat_id, 1) - 1)


def _tool_job_inner(app, message, name, arg, started):
    from COMMANDS.catchup_cmd import _process_link_message, find_unanswered_links, stop_requested
    chat_id = message.chat.id
    if name == "audio":
        url = (_URL_RE.search(arg or "") or _URL_RE.search(message.text or "") or [None])[0]
        if not url:
            return
        from COMMANDS.other_handlers import audio_command_handler
        from HELPERS.safe_messeger import fake_message
        fake = fake_message(f"/audio {url}", chat_id, original_chat_id=chat_id,
                            message_thread_id=getattr(message, "message_thread_id", None), original_message=message)
        audio_command_handler(app, fake)
        return

    if name == "catchup":
        count = max(1, min(int(re.sub(r"\D", "", arg or "") or _cfg("CATCHUP_DEFAULT", 20)), int(_cfg("CATCHUP_MAX", 200))))
        targets = find_unanswered_links(app, chat_id, message.id, count)
    else:  # download
        last = re.match(r"last\s*(\d+)", (arg or "").strip(), re.IGNORECASE)
        if last:
            targets = _history_link_messages(app, chat_id, max(1, min(int(last.group(1)), 20)))
        else:
            url = (_URL_RE.search(arg or "") or [None])[0]
            if not url:
                return
            target = copy.copy(message)
            target.text = url
            targets = [target]

    targets = _fresh_targets(chat_id, targets or [])
    if not targets:
        logger.info(f"[AI] {chat_id} {name}: nothing new to download")
        return
    with batch(app, message, len(targets) > 1):
        for target in targets:
            if stop_requested(chat_id, started):
                logger.info(f"[AI] {chat_id} {name}: stopped")
                break
            _process_link_message(app, target)


# ---------------------------------------------------------------------------
# Batches: one summary instead of a comment per video
# ---------------------------------------------------------------------------

@contextmanager
def batch(app, message, active=True):
    """While active, per-video comments are collected; at the end one summary may be posted."""
    chat_id = message.chat.id
    if not active:
        yield
        return
    with _lock:
        state = _batches.setdefault(chat_id, {"depth": 0, "metas": [], "message": message})
        state["depth"] += 1
    try:
        yield
    finally:
        with _lock:
            state["depth"] -= 1
            done = state["depth"] <= 0
            metas = state["metas"] if done else []
            trigger = state["message"]
            if done:
                _batches.pop(chat_id, None)
        if done and metas and _chat_on(chat_id) and _can_reply(chat_id, spontaneous=False):
            _executor.submit(_summary_job, app, trigger, metas)


def _summary_job(app, message, metas):
    lines = [json.dumps({k: m.get(k) for k in ("title", "uploader", "tags", "top_comments") if m.get(k)},
                        ensure_ascii=False)[:600] for m in metas[:20]]
    task = (f"Ти щойно скинув у чат {len(metas)} відео. Ось їхні метадані:\n" + "\n".join(lines)
            + "\n\nЯкщо хочеш, кинь один короткий загальний коментар до цієї пачки; якщо ні, відповідай -")
    _respond(app, message, task)


# ---------------------------------------------------------------------------
# Incoming group messages
# ---------------------------------------------------------------------------

def _bot_id(app):
    return getattr(getattr(app, "me", None), "id", None)


def _is_addressed(app, message, text) -> bool:
    bot_name = (_cfg("BOT_NAME", "") or "").lstrip("@").lower()
    if bot_name and f"@{bot_name}" in (text or "").lower():
        return True
    low = (text or "").lower()
    if any(name.lower() in low for name in _persona_names()):
        return True
    reply = getattr(message, "reply_to_message", None)
    sender = getattr(reply, "from_user", None) if reply else None
    if sender is not None:
        bot_id = _bot_id(app)
        if getattr(sender, "is_self", False) or (bot_id and sender.id == bot_id):
            return True
    return False


def _addressed_to_someone_else(app, message, text) -> bool:
    """A reply to another person, or a mention of someone who is not the bot."""
    reply = getattr(message, "reply_to_message", None)
    sender = getattr(reply, "from_user", None) if reply else None
    if sender is not None and not getattr(sender, "is_self", False) and sender.id != _bot_id(app):
        return True
    bot_name = (_cfg("BOT_NAME", "") or "").lstrip("@").lower()
    for mention in re.findall(r"@(\w+)", text or ""):
        if mention.lower() != bot_name:
            return True
    # "Макс ну ..." / "Вадим, ..." : starts with the name of someone from the chat
    first = (re.split(r"[\s,!?.:]+", (text or "").strip(), maxsplit=1) or [""])[0].lower()
    if len(first) >= 3:
        with _lock:
            names = {i["author"].split()[0].lower() for i in _history.get(message.chat.id, []) if not i.get("own")}
        names |= {n.strip().lower() for n in str(_cfg("AI_MEMBER_NAMES", "") or "").split(",") if n.strip()}
        if first in names and first != _author(message).split()[0].lower():
            return True
    return False


_dialog = {}  # chat_id -> (user_id, until): someone is talking with the bot right now


def _set_dialog(chat_id, message):
    user = getattr(message, "from_user", None)
    if user is not None:
        with _lock:
            _dialog[chat_id] = (user.id, time.time() + float(_tune(chat_id, "minutes", 5)) * 60)


def _in_dialog_with(chat_id, message) -> bool:
    user = getattr(message, "from_user", None)
    with _lock:
        partner, until = _dialog.get(chat_id, (None, 0))
    return user is not None and user.id == partner and time.time() < until


def _conversation_cooldown_ok(chat_id) -> bool:
    """In a conversation the bot is not addressed: at most one reply per AI_CONVERSATION_COOLDOWN seconds."""
    cooldown = float(_tune(chat_id, "cooldown", _cfg("AI_CONVERSATION_COOLDOWN", 90)) or 0)
    with _lock:
        return time.time() - _last_reply_at.get(chat_id, 0) >= cooldown


# ---------------------------------------------------------------------------
# Character growth: every AI_REFLECT_EVERY messages the bot looks back and may write a trait
# ---------------------------------------------------------------------------

_reflect_counts = {}


def _count_for_reflection(app, message):
    every = int(_cfg("AI_REFLECT_EVERY", 40) or 0)
    if every <= 0:
        return
    chat_id = message.chat.id
    with _lock:
        _reflect_counts[chat_id] = _reflect_counts.get(chat_id, 0) + 1
        due = _reflect_counts[chat_id] >= every
        if due:
            _reflect_counts[chat_id] = 0
    if due:
        _executor.submit(_reflect_job, chat_id)


def _reflect_job(chat_id):
    from HELPERS import persona_store
    task = ("Перечитай цей шматок переписки. Чи змінилося щось у тобі як у персонажі: нова звичка, улюблений прикол "
            "чату, слівце, яке тут вживають, ставлення до чогось? Без особистих даних людей і без повторів того, що вже є "
            "у твоєму описі. Якщо так, відповідай рівно одним маркером [[trait один рядок]]; якщо ні, відповідай -")
    try:
        _, actions = _think(chat_id, task)
    except Exception as e:
        logger.warning(f"[AI] reflection failed: {e}")
        return
    for name, arg in actions:
        if name in ("trait", "note") and arg:
            logger.info(f"[AI] {chat_id} reflection trait: {arg[:200]}")
            persona_store.add_trait(arg)
            break


def observe_group_message(app, message, text=None, source="text"):
    """
    Every text (or transcribed voice) message in an allowed group goes through here before the
    downloader: it is remembered for context and the bot answers when addressed or in a conversation.
    """
    chat_id = getattr(message.chat, "id", None)
    text = (text if text is not None else (getattr(message, "text", None) or getattr(message, "caption", None) or "")).strip()
    if not text or not _allowed_chat(chat_id):
        return
    label = "🎙 " + text if source == "voice" else text
    _remember(chat_id, _author(message), label, message.id)
    if not _chat_on(chat_id) or text.startswith("/"):
        return
    _count_for_reflection(app, message)

    author = _author(message)
    link = _URL_RE.search(text)
    has_link = bool(link)
    link_only = has_link and len(_URL_RE.sub("", text).strip()) < 4  # just a link: for the downloader
    from HELPERS.group_helpers import paused_until
    pause = paused_until(chat_id)
    # Someone already talking with the bot keeps the dialog without naming it every time
    addressed = _is_addressed(app, message, text) or (
        not link_only and _in_dialog_with(chat_id, message) and not _addressed_to_someone_else(app, message, text))
    if addressed:
        _open_conversation(chat_id)
        _set_dialog(chat_id, message)
        if _can_reply(chat_id, spontaneous=False):
            if pause is not None:
                when = "поки не покличуть" if not pause else "до " + time.strftime("%H:%M", time.localtime(pause))
                status = f" Ти зараз на перекурі ({when}) і посилання не качаєш; якщо кличуть назад до роботи, постав [[resume]]."
            else:
                from HELPERS.group_helpers import links_enabled
                if not has_link:
                    status = ""
                elif links_enabled(chat_id):
                    status = " Посилання з повідомлення бот скачає сам; коментуй, якщо є що сказати."
                else:
                    status = " Посилання тут качає інший бот, ти їх не качаєш, тільки балакаєш."
            from HELPERS import chat_settings
            skipped = chat_settings.get(chat_id, "skip_sites") or []
            if link and chat_settings.site_skipped(chat_id, link.group(0)):
                status = (" Посилання з сайту, з якого тебе попросили не качати: просто не качаєш, "
                          "не нагадуй про це, хіба що прямо спитають чому.")
            elif skipped and re.search(r"кача|скач|сайт|download", text, re.IGNORECASE):
                status += (" Зараз не качаєш з: " + ", ".join(skipped)
                           + " (вже записано, [[skip_site]] вдруге не став).")
            task = f"{author} звертається до тебе (останнє повідомлення вище). Відповідай йому в стилі чату." + status
            _executor.submit(_respond, app, message, task)
        return
    if pause is not None:
        return  # on a smoke break: quiet unless addressed directly
    if (_in_conversation(chat_id) and not link_only and not _addressed_to_someone_else(app, message, text)
            and _conversation_cooldown_ok(chat_id)):
        task = (f"Ви з чатом зараз розмовляєте. Останнє повідомлення від {author}."
                + (" У ньому посилання (бот скачає його сам); якщо розмова про нього, можеш прокоментувати." if has_link else "")
                + " Відповідай, тільки якщо воно адресоване тобі або тобі справді є що вставити нового;"
                " якщо нема що сказати, але смішно, можна лише [[react емодзі]];"
                " якщо люди говорять між собою, відповідай -")
        _executor.submit(_respond, app, message, task, False)
        return
    # Otherwise, now and then a reaction / GIF / meme on a remarkable message (also between others: it does not interrupt)
    if (not link_only and _memes_on(chat_id)
            and random.random() < float(_tune(chat_id, "react", _cfg("AI_REACT_PROBABILITY", 0.1)) or 0)):
        task = (f"Глянь на останнє повідомлення від {author}. Якщо воно смішне, емоційне чи з відсилкою, постав "
                "реакцію [[react емодзі]] (🤣 🔥 👍 🤔 😁 🤡 💯 ❤ 😱 🗿 👀 тощо; 😂 нема, бери 🤣); якщо це цитата чи мем з гри, фільму, "
                "інтернету, краще [[gif англійський запит]] або [[meme ...]] (шаблони через [[help]]), можна й [[sticker емодзі]]. "
                "Відповідай лише маркером. Якщо воно зовсім буденне, відповідай -")
        _executor.submit(_respond, app, message, task, True, True)


def _private_allowed(user_id) -> bool:
    """AI_PRIVATE_USERS: None = admins, "all", "off", or a list of ids."""
    setting = getattr(Config, "AI_PRIVATE_USERS", None)
    if setting in (None, ""):
        allowed = _cfg("ADMIN", []) or []
    else:
        value = str(setting).strip().lower()
        if value in ("off", "none", "0", "no", "false"):
            return False
        if value in ("all", "*", "everyone"):
            return True
        allowed = [x for x in re.split(r"[,;\s]+", value) if x]
    return str(user_id) in {str(x) for x in (allowed if isinstance(allowed, (list, tuple, set)) else [allowed])}


def observe_private_message(app, message) -> bool:
    """
    Private chat with the persona (by default only the owner/admins). Called by the private text
    handler for messages nothing else handled (no link, command or settings input).
    Returns True when the persona took the message.
    """
    chat = getattr(message, "chat", None)
    chat_id = getattr(chat, "id", None)
    user = getattr(message, "from_user", None)
    if not chat_id or chat_id < 0 or not user or not ai_enabled() or not _cfg("AI_ENABLED", True):
        return False
    if not _private_allowed(user.id):
        return False
    from HELPERS import chat_settings
    if not chat_settings.get(chat_id, "ai"):  # switched off in /menu -> Private
        return False
    text = (getattr(message, "text", None) or getattr(message, "caption", None) or "").strip()
    if not text or text.startswith("/"):
        return False
    author = _author(message)
    _remember(chat_id, author, text, message.id)
    task = (f"{author} пише тобі в особисті (не в груповому чаті). Відповідай йому у своєму стилі, "
            "коротко і по-людськи, як другу в особистих.")
    _executor.submit(_respond, app, message, task, False)
    return True


def observe_media(app, message):
    """Stickers and GIFs people send: remembered as context and as material the bot can reuse."""
    chat_id = getattr(message.chat, "id", None)
    if not _allowed_chat(chat_id):
        return
    sticker = getattr(message, "sticker", None)
    animation = getattr(message, "animation", None)
    _load_pools(chat_id)
    with _lock:
        if sticker is not None and getattr(sticker, "file_id", None):
            pool = _stickers.setdefault(chat_id, deque(maxlen=int(_cfg("AI_STICKER_POOL", 60) or 60)))
            if all(fid != sticker.file_id for fid, _ in pool):
                pool.append((sticker.file_id, getattr(sticker, "emoji", "") or ""))
        if animation is not None and getattr(animation, "file_id", None):
            pool = _gifs.setdefault(chat_id, deque(maxlen=int(_cfg("AI_GIF_POOL", 40) or 40)))
            if animation.file_id not in pool:
                pool.append(animation.file_id)
    _save_pools(chat_id)
    if sticker is not None:
        _remember(chat_id, _author(message), f"[стікер {getattr(sticker, 'emoji', '') or ''}]".strip(), message.id)
    elif animation is not None:
        _remember(chat_id, _author(message), "[гіфка]", message.id)
    from HELPERS.group_helpers import paused_until
    addressed = _is_addressed(app, message, getattr(message, "caption", "") or "")
    if _chat_on(chat_id) and (addressed or (_in_conversation(chat_id) and paused_until(chat_id) is None)):
        if _can_reply(chat_id, spontaneous=False):
            task = (f"{_author(message)} кинув стікер/гіфку. Можеш відповісти текстом, реакцією або своїм "
                    "[[sticker емодзі]]/[[gif]]; якщо нема що сказати, відповідай -")
            _executor.submit(_respond, app, message, task)


# ---------------------------------------------------------------------------
# Comments on downloaded videos
# ---------------------------------------------------------------------------

_META_KEYS = ("title", "uploader", "channel", "uploader_id", "description", "tags", "categories",
              "duration", "view_count", "like_count", "comment_count", "upload_date", "extractor_key",
              "webpage_url", "track", "artist", "album")


def _compact_metadata(info: dict) -> dict:
    meta = {k: info.get(k) for k in _META_KEYS if info.get(k) not in (None, "", [], {})}
    if isinstance(meta.get("description"), str):
        meta["description"] = meta["description"][:800]
    if isinstance(meta.get("tags"), list):
        meta["tags"] = meta["tags"][:20]
    comments = info.get("comments") or []
    if isinstance(comments, list) and comments:
        top = sorted((c for c in comments if isinstance(c, dict) and c.get("text")),
                     key=lambda c: c.get("like_count") or 0, reverse=True)[:8]
        meta["top_comments"] = [c["text"][:200] for c in top]
    return meta


def remember_video(message, info_dict):
    """Store metadata of a video being sent in reply to `message` (called from the downloader)."""
    try:
        chat_id = message.chat.id
        if not _chat_on(chat_id) or not _allowed_chat(chat_id) or not isinstance(info_dict, dict):
            return
        with _lock:
            _pending_videos[(chat_id, message.id)] = _compact_metadata(info_dict)
            if len(_pending_videos) > 50:
                _pending_videos.pop(next(iter(_pending_videos)))
    except Exception as e:
        logger.debug(f"[AI] remember_video failed: {e}")


def _comment_job(app, message, meta):
    task = ("Ти щойно скинув у чат відео за посиланням від " + _author(message) + ". Ось його метадані (JSON):\n"
            + json.dumps(meta, ensure_ascii=False)[:3000]
            + "\n\nКинь одну коротку репліку до цього відео в стилі чату (не переказуй опис), можна реакцію чи стікер. "
              "Якщо нічого не спадає на думку, відповідай -")
    _respond(app, message, task)


def after_video(func):
    """Decorator for the downloader: after it returns, maybe comment (or add to the running batch)."""
    @functools.wraps(func)
    def wrapper(app, message, *args, **kwargs):
        try:
            return func(app, message, *args, **kwargs)
        finally:
            try:
                chat_id = message.chat.id
                with _lock:
                    meta = _pending_videos.pop((chat_id, message.id), None)
                    state = _batches.get(chat_id)
                    if meta and state is not None:
                        state["metas"].append(meta)
                        meta = None
                probability = float(_tune(chat_id, "comment", _cfg("AI_COMMENT_PROBABILITY", 0.3)) or 0)
                if (meta and _chat_on(chat_id) and random.random() < probability
                        and _can_reply(chat_id, spontaneous=True)):
                    _executor.submit(_comment_job, app, message, meta)
            except Exception as e:
                logger.debug(f"[AI] after_video hook failed: {e}")
    return wrapper
