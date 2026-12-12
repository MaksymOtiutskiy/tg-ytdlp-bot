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
from HELPERS import ai_learn
from HELPERS import ai_memory
from HELPERS import ai_prompts as P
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
# Prompts (HELPERS/ai_prompts.py)
# ---------------------------------------------------------------------------

_MARKER_RE = re.compile(r"\[\[\s*(\w+)\s*(.*?)\]\]", re.DOTALL)
# the model sometimes writes a marker with single brackets: "[reply 15] text"
_LOOSE_MARKERS = ("reply", "react", "voice", "circle", "gif", "sticker", "meme", "poll", "dice", "group")
_LOOSE_RE = re.compile(r"(?<!\[)\[\s*(" + "|".join(_LOOSE_MARKERS) + r")\b([^\[\]]*)\](?!\])", re.IGNORECASE)
# context labels the model may echo back at the start of its answer
_ECHO_RE = re.compile(r"^\s*(#\d+\s*)?(\[reply to [^\]]*\]\s*)?", re.IGNORECASE)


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
_video_meta = {}          # (chat_id, link message id) -> metadata, kept for replies to the video later
_batches = {}             # chat_id -> {"depth": int, "metas": list, "reply_to": id}
_pool_desc = {}           # sticker / GIF file_id -> what it shows (HELPERS/ai_vision.py)
_sent_stickers = {}       # chat_id -> deque of sticker file_ids the persona sent lately
_lock = threading.RLock()
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ai-buddy")
# Watching videos (download, frames, speech) and link metadata take long: their own small pool, so the
# talking above never waits behind them
_watch_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ai-watch")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
# A download marker is followed only when the person actually asked for a download
_DOWNLOAD_ASK_RE = P.words("download")
_PROMISE_RE = P.words("promise")
_HANDOVER_RE = P.words("handover")


def _author(message) -> str:
    user = getattr(message, "from_user", None)
    if user is None:
        sender_chat = getattr(message, "sender_chat", None)
        return getattr(sender_chat, "title", None) or P.SOMEONE
    return " ".join(x for x in (user.first_name, user.last_name) if x) or user.username or P.SOMEONE


def _persona_names():
    """AI_PERSONA_NAME may list several names and nicknames, separated by commas: "Name, Nick"."""
    raw = str(_cfg("AI_PERSONA_NAME", "") or "")
    return [n.strip() for n in re.split(r"[,;|]", raw) if n.strip()]


def _persona_name() -> str:
    names = _persona_names()
    return names[0] if names else ""


def _hist(chat_id):
    """The chat's recent messages; loaded from MongoDB after a restart."""
    size = int(_cfg("AI_HISTORY_SIZE", 40) or 40)
    with _lock:
        hist = _history.get(chat_id)
        if hist is not None and hist.maxlen == size:
            return hist
    stored = [] if hist is not None else list(ai_memory.get(chat_id).get("history") or [])
    with _lock:
        hist = _history.get(chat_id)
        hist = deque(hist if hist is not None else stored, maxlen=size)
        _history[chat_id] = hist
        return hist


def _remember(chat_id, author, text, message_id=None, own=False, user_id=None, raw=None):
    if not text:
        return
    hist = _hist(chat_id)
    with _lock:
        hist.append({"id": message_id, "author": author, "text": text[:500], "uid": user_id, "admin": _is_admin(user_id),
                     "raw": (raw or "")[:500] if raw and raw != text else None,
                     "links": _URL_RE.findall(text), "own": own, "at": int(time.time())})
        items = list(hist)
    ai_memory.touch(chat_id, items)
    if not own:
        _maybe_summarize(chat_id)
        if int(chat_id) < 0:
            ai_learn.maybe_learn(chat_id, items)  # the chat's phrasing and how to talk with each person


def _is_admin(user_id) -> bool:
    return bool(user_id) and str(user_id) in {str(x) for x in (_cfg("ADMIN", []) or [])}


def _where(chat_id) -> str:
    """Which chat this is, who is here, and the admin's standing rules for it."""
    memory = ai_memory.get(chat_id)
    if int(chat_id) < 0:
        with _lock:
            names = sorted({i["author"] for i in _hist(chat_id) if not i.get("own")})
        members = P.WHERE_MEMBERS.format(names=", ".join(names[:12])) if names else ""
        text = P.WHERE_GROUP.format(title=memory.get("title") or "?", members=members)
    else:
        with _lock:
            author = next((i["author"] for i in reversed(_hist(chat_id)) if not i.get("own")), P.SOMEONE)
        text = P.WHERE_PRIVATE.format(author=author)
    rules = [r for r in memory.get("rules") or [] if r]
    if rules:
        text += P.RULES.format(rules="\n".join(f"- {r}" for r in rules))
    return text + "\n"


def _transcript(chat_id, count=None) -> str:
    """The latest AI_CONTEXT_MESSAGES lines, numbered by their place in the whole history. Lines older than
    AI_CONTEXT_HOURS (12) are left out (the notes cover them) and a pause of 2+ hours is marked, so an old
    conversation is not taken for the current one."""
    count = count or int(_cfg("AI_CONTEXT_MESSAGES", 20) or 20)
    max_age = float(_cfg("AI_CONTEXT_HOURS", 12) or 12) * 3600
    with _lock:
        items = list(_hist(chat_id))
    start = max(0, len(items) - count)
    now, lines, previous = time.time(), [], None
    for n, i in enumerate(items[start:], start + 1):
        at = float(i.get("at") or 0)
        if at and now - at > max_age:
            continue
        if previous and at and at - previous >= 7200:
            lines.append(P.TIME_GAP.format(hours=int((at - previous) // 3600)))
        previous = at or previous
        lines.append(f"#{n} " + (P.YOU + " " if i.get("own") else "") + i["author"]
                     + (P.ADMIN_MARK if i.get("admin") else "") + f": {i['text'][:300]}")
    return "\n".join(lines) or P.QUIET


def _own_recent(chat_id, count=6):
    with _lock:
        return [i["text"] for i in _hist(chat_id) if i.get("own")][-count:]


def _too_similar(chat_id, text) -> bool:
    """Guard against the model looping on its own phrasing."""
    import difflib
    low = text.lower()
    tail = " ".join(low.split()[-4:])
    for old in _own_recent(chat_id):
        old = old.lower()
        if difflib.SequenceMatcher(None, low, old).ratio() > 0.6:
            return True
        # the same ending in two replies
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
    system = P.PERSONA.format(name_part=P.NAME_PART.format(name=name) if name else "",
                              language=P.language_name(), pause_default=_pause_default())
    if character:
        system += P.CHARACTER_HEADER + character
    extra = _cfg("AI_EXTRA_PROMPT", "")
    if extra:
        system += P.EXTRA_HEADER + extra
    try:
        from HELPERS import voice_out
        if not voice_out.enabled():
            system += P.NO_VOICE
    except Exception:
        system += P.NO_VOICE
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
        _pool_desc.update(data.get("desc") or {})


def _save_pools(chat_id):
    from HELPERS import state_store
    if not state_store.enabled():
        return
    with _lock:
        stickers = [list(x) for x in _stickers.get(chat_id, [])]
        gifs = list(_gifs.get(chat_id, []))
        used = {x[0] for x in stickers} | set(gifs)
        data = {"stickers": stickers, "gifs": gifs, "desc": {k: v for k, v in _pool_desc.items() if k in used}}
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


def _reply_kwargs(reply_to=None, thread_id=None, quote=None):
    from pyrogram.types import ReplyParameters
    kwargs = {}
    if reply_to:
        kwargs["reply_parameters"] = (ReplyParameters(message_id=reply_to, quote=quote) if quote
                                      else ReplyParameters(message_id=reply_to))
    if thread_id:
        kwargs["message_thread_id"] = thread_id
    return kwargs


def _send_text(app, chat_id, text, reply_to=None, thread_id=None, quote=None):
    try:
        sent = app.send_message(chat_id, text, **_reply_kwargs(reply_to, thread_id, quote))
    except Exception as e:
        if not quote:
            logger.warning(f"[AI] Failed to send message: {e}")
            return
        logger.info(f"[AI] quote refused ({e}), sending without it")
        return _send_text(app, chat_id, text, reply_to, thread_id)
    _mark_replied(chat_id)
    _remember(chat_id, _persona_name() or P.YOU, text, getattr(sent, "id", None), own=True)
    logger.info(f"[AI] {chat_id} <- {text[:300]}")


def _send_sticker(app, chat_id, emoji, reply_to=None, thread_id=None):
    _load_pools(chat_id)
    with _lock:
        pool = list(_stickers.get(chat_id, []))
    if not pool:
        return False
    with _lock:
        recent = list(_sent_stickers.setdefault(chat_id, deque(maxlen=12)))
    file_id = ai_learn.pick_sticker([(f, e, _pool_desc.get(f) or "") for f, e in pool], emoji, recent) or _pick(pool, emoji)
    with _lock:
        _sent_stickers[chat_id].append(file_id)
    try:
        app.send_sticker(chat_id, file_id, **_reply_kwargs(reply_to, thread_id))
        _mark_replied(chat_id)
        emoji_of = dict(pool).get(file_id, "")
        _remember(chat_id, _persona_name() or P.YOU, _label(P.STICKER.format(emoji=emoji_of).replace(" ]", "]"),
                                                            _pool_desc.get(file_id)), own=True)
        return True
    except Exception as e:
        logger.warning(f"[AI] Failed to send sticker: {e}")
        return False


def _pick(pool, want):
    """A pool item (file_id) for an emoji or words: same emoji, else most words of its description."""
    want = (want or "").strip()
    items = [(x[0], x[1] if len(x) > 1 else "") for x in pool]
    if want:
        by_emoji = [fid for fid, e in items if e and (want in e or e in want)]
        if by_emoji:
            return random.choice(by_emoji)
        words = {w for w in re.findall(r"\w{3,}", want.lower())}
        if words:
            scored = [(sum(w in (_pool_desc.get(fid) or "").lower() for w in words), fid) for fid, _ in items]
            best = max(scored)[0] if scored else 0
            if best:
                return random.choice([fid for score, fid in scored if score == best])
    return random.choice([fid for fid, _ in items])


def _label(label, desc):
    """'[photo]' + 'a cat on a vacuum' -> '[photo: a cat on a vacuum]'."""
    return f"{label[:-1]}: {desc}]" if desc and label.endswith("]") else label


def _best_known_gif(chat_ids, query):
    """A GIF people sent in these chats whose description fits the query well (most of its words)."""
    words = {w for w in re.findall(r"\w{3,}", (query or "").lower())}
    if not words:
        return None
    best, best_score = None, 0
    for cid in chat_ids:
        _load_pools(cid)
        with _lock:
            pool = list(_gifs.get(cid, []))
        for fid in reversed(pool):  # newest first: "the GIF he just sent"
            desc = (_pool_desc.get(fid) or "").lower()
            score = sum(w in desc for w in words)
            if score > best_score:
                best, best_score = fid, score
    # one or two words: all of them must fit; longer queries: at least half (and two) of the words
    need = len(words) if len(words) <= 2 else max(2, len(words) // 2)
    return best if best_score >= need else None


def _send_gif(app, chat_id, reply_to=None, thread_id=None, query=None, groups=()):
    """GIF from the internet for a query (GIPHY), otherwise one people sent in the chat. In a private
    chat a GIF from the person's groups that fits the query comes first (they ask for one they saw)."""
    from HELPERS import media_search
    known = _best_known_gif([chat_id, *groups], query) if groups else None
    if known:
        try:
            app.send_animation(chat_id, known, **_reply_kwargs(reply_to, thread_id))
            _mark_replied(chat_id)
            _remember(chat_id, _persona_name() or P.YOU, _label(P.GIF, _pool_desc.get(known) or query), own=True)
            return True
        except Exception as e:
            logger.warning(f"[AI] Failed to send a GIF from the group: {e}")
    url = media_search.search_gif(query) if query else None
    if url:
        try:
            app.send_animation(chat_id, url, **_reply_kwargs(reply_to, thread_id))
            _mark_replied(chat_id)
            _remember(chat_id, _persona_name() or P.YOU, _label(P.GIF, query), own=True)
            return True
        except Exception as e:
            logger.warning(f"[AI] Failed to send GIF from the internet: {e}")
    _load_pools(chat_id)
    with _lock:
        pool = list(_gifs.get(chat_id, []))
    if not pool:
        return False
    file_id = _pick([(f, "") for f in pool], query)
    try:
        app.send_animation(chat_id, file_id, **_reply_kwargs(reply_to, thread_id))
        _mark_replied(chat_id)
        _remember(chat_id, _persona_name() or P.YOU, _label(P.GIF, _pool_desc.get(file_id) or query), own=True)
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


_EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2764]\ufe0f?")
_recent_emoji = {}  # chat id -> the bot's latest emoji (reactions and in its lines)


def _used_emoji(chat_id, emoji):
    with _lock:
        recent = _recent_emoji.setdefault(chat_id, deque(maxlen=8))
        for e in emoji:
            recent.append(e.replace("\ufe0f", ""))


def _recent(chat_id, count=4) -> list:
    with _lock:
        known = chat_id in _recent_emoji
    if not known:  # after a restart: what its own latest lines had
        own = [i.get("text", "") for i in list(_hist(chat_id)) if i.get("own")][-6:]
        _used_emoji(chat_id, [e for line in own for e in _EMOJI_RE.findall(line)])
    with _lock:
        return list(_recent_emoji.get(chat_id, ()))[-count:]


def _less_emoji(chat_id, text, actions, must=False):
    """No emoji the bot just used: dropped from the text, another reaction (or none)."""
    recent = set(_recent(chat_id))
    if text:
        seen = set()
        def keep(m):
            e = m.group(0).replace("\ufe0f", "")
            if e in recent or e in seen:  # one used just now, or the same one twice in this line
                return ""
            seen.add(e)
            return m.group(0)
        text = re.sub(r"[ \t]{2,}", " ", _EMOJI_RE.sub(keep, text)).strip()
    kept = []
    for name, arg in actions:
        if name == "react" and _reaction_emoji(arg or "") in recent:
            if must and not text and not any(a[0] != "react" for a in actions):
                fresh = [e for e in ("👀", "🗿", "🤔", "🫡", "👍") if e not in recent]
                kept.append((name, fresh[0] if fresh else "👀"))
            continue
        kept.append((name, arg))
    return text, kept


def _react(app, chat_id, message_id, emoji):
    if not message_id or not emoji:
        return
    emoji = _reaction_emoji(emoji)
    _used_emoji(chat_id, [emoji])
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
    raw = _ECHO_RE.sub("", raw or "", count=1)
    actions = [(name.lower(), arg.strip()) for name, arg in _MARKER_RE.findall(raw)]
    raw = _MARKER_RE.sub("", raw)
    actions += [(name.lower(), arg.strip()) for name, arg in _LOOSE_RE.findall(raw)]
    text = _LOOSE_RE.sub("", raw).strip().strip('"').strip()
    for prefix in filter(None, (*_persona_names(), _cfg("BOT_NAME", None))):
        if text.lower().startswith(prefix.lower() + ":"):
            text = text[len(prefix) + 1:].strip()
    if text in ("-", "—", "–") or len(text) <= 1:
        text = ""
    return text[:800], actions


def _tools_help() -> str:
    from HELPERS import media_search
    meme = P.MEME_HELP.format(names=media_search.template_names()) if media_search.imgflip_enabled() else ""
    return P.TOOLS_HELP.format(meme_help=meme)


def _memory_text(chat_id) -> str:
    summary = (ai_memory.get(chat_id).get("summary") or "").strip()
    return P.MEMORY.format(summary=summary) if summary else ""


def _lore_keys_re(keys):
    stems = [re.escape(k[:-2] if len(k) >= 6 else k) for k in keys if k and len(k) >= 3]
    return re.compile(r"(?<!\w)(" + "|".join(stems) + r")", re.IGNORECASE) if stems else None


def _lore_text(chat_ids, recent=6, limit=4) -> str:
    """World info: entries whose keyword is in the latest messages of the first chat (others: extra sources)."""
    with _lock:
        talk = " ".join(i.get("text", "") for i in list(_hist(chat_ids[0]))[-recent:]).lower()
    if not talk:
        return ""
    found = []
    for chat in chat_ids:
        for entry in ai_memory.get(chat).get("lore") or []:
            pattern = _lore_keys_re(entry.get("keys") or [])
            if pattern and pattern.search(talk) and entry.get("text") not in found:
                found.append(entry.get("text"))
            if len(found) >= limit:
                break
    return P.LORE.format(entries="\n".join(f"- {t}" for t in found)) if found else ""


def _habits(chat_id) -> str:
    """Openings the persona used in two or more of its recent lines ("I'm a bot, not...")."""
    starts = [" ".join(re.findall(r"\w+", t.lower())[:2]) for t in _own_recent(chat_id, 8)]
    repeated = sorted({x for x in starts if x and starts.count(x) >= 2})
    return P.HABITS.format(starts=", ".join(f"«{x}»" for x in repeated)) if repeated else ""


def _think(chat_id, task: str, context: str = "", lore_from=()):
    """Ask the model; give it the bot's command list only if it asks for it with [[help]]."""
    system = _system_prompt(chat_id)  # stable: the provider caches it
    with _lock:
        uids = list(dict.fromkeys(i.get("uid") for i in list(_hist(chat_id))[-20:] if i.get("uid") and not i.get("own")))
    learned = (ai_learn.expressions_hint(chat_id) if int(chat_id) < 0 else "") + ai_learn.profiles_hint(chat_id, uids)
    lore = _lore_text([chat_id, *lore_from])
    content = _where(chat_id) + _memory_text(chat_id) + learned + lore + context + P.HISTORY.format(transcript=_transcript(chat_id), task=task + _habits(chat_id))
    messages = [{"role": "user", "content": content}]
    steps = int(_cfg("AI_TOOL_STEPS", 2) or 2)
    max_tokens = int(_cfg("AI_CHAT_MAX_TOKENS", 700) or 700)
    text, actions = "", []
    for _ in range(max(1, steps)):
        raw = ai_client.complete(system, messages, max_tokens=max_tokens)
        text, actions = _parse(raw)
        if not any(name == "help" for name, _ in actions):
            break
        messages += [{"role": "assistant", "content": raw or "[[help]]"},
                     {"role": "user", "content": _tools_help()}]
    return text, [a for a in actions if a[0] != "help"]


def _history_message_id(chat_id, number):
    """Message id of line #number of the transcript (None if unknown)."""
    try:
        index = int(re.sub(r"\D", "", str(number))) - 1
    except ValueError:
        return None
    with _lock:
        items = list(_hist(chat_id))
    if 0 <= index < len(items) and not items[index].get("own"):
        return items[index].get("id")
    return None


def _history_item(chat_id, message_id):
    with _lock:
        for item in reversed(_hist(chat_id)):
            if item.get("id") == message_id and not item.get("own"):
                return item
    return None


def _quote_for(chat_id, message_id, fragment):
    """A Telegram quote must be an exact piece of the message: find it case-insensitively."""
    fragment = (fragment or "").strip().strip('"«»').strip()
    item = _history_item(chat_id, message_id)
    if not fragment or not item:
        return None
    original = item.get("raw") or item.get("text") or ""
    at = original.lower().find(fragment.lower())
    return original[at:at + len(fragment)] if at >= 0 else None


def _typing_pause(text, quiet=False):
    """A person needs a moment to type: AI_TYPING_CPS characters per second, at most 8 s."""
    if quiet or not text:
        return
    cps = float(_cfg("AI_TYPING_CPS", 12) or 0)
    if cps > 0:
        time.sleep(min(8.0, len(text) / cps) * random.uniform(0.6, 1.0))


def _answered(chat_id, message_id, mark=False) -> bool:
    """Messages already answered, shared through MongoDB: after a hand-over (home <-> cloud) the other
    instance gets the same messages again and must not answer them a second time."""
    if not message_id or chat_id is None:
        return False
    from HELPERS import state_store
    key = f"ai_answered:{chat_id}"
    with _lock:
        local = _answered_ids.setdefault(chat_id, deque(maxlen=100))
        if message_id in local and not mark:
            return True
    done = state_store.kv_get(key, []) if state_store.enabled() else []
    if not mark:
        return message_id in (done or [])
    with _lock:
        local.append(message_id)
    if state_store.enabled():
        state_store.kv_set(key, ([i for i in (done or []) if i != message_id] + [message_id])[-100:])
    return True


_answered_ids = {}


def _respond(app, message, task, reply=True, markers_only=False, text_allowed=True, must=False, context="",
             lore_from=(), dedup=True, budget_free=None):
    """dedup=False: a remark about something that happened (a finished download, a batch), not an answer to
    the message it hangs on, so it neither skips an already answered message nor marks it answered.
    must: think first and never stay silent; budget_free (default: same as must) also skips the token budget,
    which only an answer to someone talking to the persona should."""
    chat_id = message.chat.id
    thread_id = getattr(message, "message_thread_id", None)
    if budget_free is None:
        budget_free = must
    if not budget_free and not ai_client.budget_ok():
        logger.info(f"[AI] {chat_id} skipped a remark: token budget")
        return
    asked_id = getattr(message, "id", None)
    asked_chat = chat_id  # [[group]] and [[reply N]] below may point the answer elsewhere
    real = dedup and isinstance(asked_id, int) and not markers_only
    if real and _answered(chat_id, asked_id):
        logger.info(f"[AI] {chat_id} message {message.id} was answered already")
        return
    reading = _text_to_read(message) if real and must else ""
    if reading:  # "read this aloud": the voice message is the answer
        from HELPERS import voice_out
        sent = voice_out.enabled() and voice_out.send_spoken(
            app, chat_id, reading, kind="voice", reply_to=message.id, thread_id=thread_id, max_chars=READ_MAX_CHARS)
        logger.info(f"[AI] {chat_id} read aloud {len(reading)} chars: {sent}")
        if sent:
            _mark_replied(chat_id)
            _remember(chat_id, _persona_name() or P.YOU, P.VOICE + P.READ_ALOUD.format(chars=len(reading)), own=True)
            if dedup:
                _answered(chat_id, asked_id, mark=True)
            return True
    with typing(app, chat_id, thread_id) if not markers_only else _nullcontext():
        with ai_client.deep() if must else _nullcontext():  # talked to directly: worth thinking first
            recent = _recent(chat_id)
            text, actions = _think(chat_id, task + (P.RECENT_EMOJI.format(emoji=" ".join(recent)) if recent else ""),
                                   context, lore_from)
            text, actions = _less_emoji(chat_id, text, actions, must)
        if not text_allowed:
            text = ""
        _typing_pause(text, quiet=markers_only)
    # [[group]] in a private chat: the answer goes to the group the person is in
    if chat_id > 0 and any(name == "group" for name, _ in actions):
        group = _shared_group(app, getattr(getattr(message, "from_user", None), "id", None))
        if group:
            _react(app, chat_id, message.id, "👌")
            message = _retarget(message, group)
            chat_id, thread_id, reply = group, None, False
            actions = [a for a in actions if a[0] not in ("react", "reply")]
    actions = [a for a in actions if a[0] != "group"]
    # [[reply N]] / [[reply N | words]]: answer (and quote) an older message of the history
    target, quote = None, None
    for name, arg in actions:
        if name == "reply":
            number, _, fragment = (arg or "").partition("|")
            target = _history_message_id(chat_id, number) or target
            if target and fragment:
                quote = _quote_for(chat_id, target, fragment)
    actions = [a for a in actions if a[0] != "reply"]
    if target:
        reply = True
        message = copy.copy(message)
        message.id = target
    if must and not text and not actions and not markers_only:
        actions = [("react", "👀")]  # addressed: never ignore, at least show it was read
    if text and not markers_only and _too_similar(chat_id, text):
        logger.info(f"[AI] {chat_id} dropped a repeated reply: {text[:120]}")
        text = ""
    spoken = [a for a in actions if a[0] in ("voice", "circle")]
    if spoken and not markers_only:
        # the text next to a voice marker is the caption of the act, not a second message
        actions = [a for a in actions if a[0] not in ("voice", "circle")]
        from HELPERS.voice_out import split_mood
        for name, arg in spoken:
            said = arg or text
            if said and _say(app, message, name, said, reply) and text:
                # the same words were just spoken: do not send them again as text (a transcript)
                spoken_words = set(re.findall(r"\w+", split_mood(said)[1].lower()))
                text_words = set(re.findall(r"\w+", text.lower()))
                if not text_words or len(text_words & spoken_words) >= len(text_words) / 2:
                    text = ""
    asked_text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    asked = _PROMISE_RE.search(asked_text)
    # "[[meme]]" without a template is useless: replace it with a real meme or GIF
    empty_meme = any(name == "meme" and "|" not in (arg or "") for name, arg in actions)
    actions = [a for a in actions if not (a[0] == "meme" and "|" not in (a[1] or ""))]
    has_media = any(name in ("gif", "meme", "sticker") for name, _ in actions)
    promised = bool(text) and not markers_only and (_PROMISE_RE.search(text) or (asked and _HANDOVER_RE.search(text)))
    if (empty_meme or promised) and not has_media and _memes_on(chat_id):
        actions += _media_for(chat_id, text or asked_text)
    failed, went_out = [], 0
    if promised:
        # "here you go": send the thing first, and do not say it if nothing could be sent
        media = [a for a in actions if a[0] in ("gif", "meme", "sticker")]
        actions = [a for a in actions if a[0] not in ("gif", "meme", "sticker")]
        failed = _run_actions(app, message, media)
        went_out += len(media) - len(failed)
        # the thing handed over may be a download, a poll... rather than a picture: then the words stay
        other = any(a[0] in ("download", "audio", "catchup", "agent", "poll", "dice") for a in actions)
        if (media and len(failed) == len(media)) or (not media and not other):  # nothing went out with it
            logger.info(f"[AI] {chat_id} nothing to hand over, dropped: {text[:120]}")
            _remember(chat_id, _persona_name() or P.YOU, P.MEDIA_NOT_SENT, own=True)
            text = ""
            actions.append(("react", "🤷"))
    if text and not markers_only:
        _open_conversation(chat_id)
        _send_text(app, chat_id, text, reply_to=message.id if reply else None, thread_id=thread_id, quote=quote)
        _used_emoji(chat_id, _EMOJI_RE.findall(text))
    late_failed = _run_actions(app, message, actions)
    went_out += len(actions) - len(late_failed)
    if any(f in ("gif", "meme", "sticker") for f in late_failed) and not promised:
        _remember(chat_id, _persona_name() or P.YOU, P.MEDIA_NOT_SENT, own=True)
    sent = bool(text or spoken or went_out)
    if sent and real:
        _answered(asked_chat, asked_id, mark=True)
    return sent


def _retarget(message, chat_id):
    """A copy of the message that points at another chat (the answer goes there, as a new message)."""
    clone = copy.copy(message)
    clone.chat = copy.copy(message.chat)
    clone.chat.id = chat_id
    clone.id = None
    clone.message_thread_id = None
    clone.reply_to_message = None
    return clone


_members = {}  # (group id, user id) -> (is member, checked at)


def _shared_group(app, user_id):
    """The first allowed group the user is a member of."""
    groups = _shared_groups(app, user_id, first=True)
    return groups[0] if groups else None


def _shared_groups(app, user_id, first=False):
    """Allowed groups the user is a member of (checked with Telegram, cached for an hour)."""
    found = []
    if not user_id:
        return found
    for group in _cfg("ALLOWED_GROUP", []) or []:
        key = (group, user_id)
        with _lock:
            known = _members.get(key)
        if known and time.time() - known[1] < 3600:
            if known[0]:
                found.append(group)
                if first:
                    return found
            continue
        member = False
        try:
            from pyrogram import enums
            status = app.get_chat_member(group, user_id).status
            member = status not in (enums.ChatMemberStatus.LEFT, enums.ChatMemberStatus.BANNED)
        except Exception as e:
            logger.debug(f"[AI] membership {group}/{user_id}: {e}")
        with _lock:
            _members[key] = (member, time.time())
        if member:
            found.append(group)
            if first:
                return found
    return found


_READ_ALOUD_RE = re.compile(r"(зачитай|прочитай|прочти|начитай|озвуч\w*|read (?:it |this )?(?:out|aloud)|read this)",
                            re.IGNORECASE)
READ_MAX_CHARS = 15000  # about 15 minutes of speech


def _text_to_read(message) -> str:
    """"Read this aloud" with a text: the text itself, word for word, without the model retyping it (a long text
    would not fit in its answer). The text is the replied message, or what follows the request in this one."""
    asked = (getattr(message, "text", None) or getattr(message, "caption", None) or "").strip()
    # the request may stand anywhere ("...my thoughts. Read aloud the following text: <text>"): the last one counts
    # (an instruction line: the word is near the start of its line, not deep inside a paragraph)
    matches = [m for m in _READ_ALOUD_RE.finditer(asked) if m.start() - (asked.rfind("\n", 0, m.start()) + 1) < 120]
    if not matches:
        return ""
    match = matches[-1]
    reply = getattr(message, "reply_to_message", None)
    replied = (getattr(reply, "text", None) or getattr(reply, "caption", None) or "").strip() if reply else ""
    if len(replied) >= 40:
        return replied
    rest = asked[match.end():].lstrip(" :,.-—\n")
    first_line, _, body = rest.partition("\n")
    # "read this: <text>" or "read it\n<text>": the text after the request
    candidate = body.strip() if len(first_line) < 60 and len(body.strip()) >= 150 else rest
    return candidate if len(candidate) >= 150 else ""


def _say(app, message, kind, text, reply=True) -> bool:
    """[[voice ...]] / [[circle ...]]: speak the text; falls back to plain text when speech is unavailable."""
    from HELPERS import voice_out
    chat_id = message.chat.id
    thread_id = getattr(message, "message_thread_id", None)
    mood, text = voice_out.split_mood(text)  # [[voice angry | text]]
    sent = voice_out.enabled() and voice_out.send_spoken(app, chat_id, text, kind=kind, mood=mood,
                                                         reply_to=message.id if reply else None, thread_id=thread_id)
    if sent:
        _mark_replied(chat_id)
        _open_conversation(chat_id)
        _remember(chat_id, _persona_name() or P.YOU, P.VOICE + voice_out.plain(text), own=True)
        return True
    logger.info(f"[AI] {chat_id} {kind} not available, sending text")
    _send_text(app, chat_id, voice_out.plain(text), reply_to=message.id if reply else None, thread_id=thread_id)
    return True


def explain_failure(chat_id, reason: str, url: str = "") -> str:
    """The persona's short reply when a download failed ('' if the AI is off here or gives nothing)."""
    if not _chat_on(chat_id) or (int(chat_id) > 0 and not _private_allowed(chat_id)):
        return ""
    site = re.sub(r"^www\.", "", (re.findall(r"https?://([^/\s]+)", url or "") or [""])[0])
    try:
        text, _ = _think(chat_id, P.FAILURE.format(site=P.FAILURE_SITE.format(site=site) if site else "",
                                                   reason=reason))
    except Exception as e:
        logger.info(f"[AI] {chat_id} failure reply failed: {e}")
        return ""
    if text:
        _remember(chat_id, _persona_name() or P.YOU, text, own=True)
    return text


def _media_for(chat_id, about: str):
    """One more short call for a GIF or a meme that fits the moment; a plain GIF if the model gives none."""
    from HELPERS import media_search
    templates = ""
    if media_search.imgflip_enabled():
        templates = P.MEDIA_TEMPLATES.format(names=media_search.template_names())
    try:
        _, extra = _think(chat_id, P.MEDIA_FOR.format(about=about[:200], templates=templates))
        media = [a for a in extra if a[0] == "gif" or a[0] == "sticker" or (a[0] == "meme" and "|" in (a[1] or ""))]
    except Exception as e:
        logger.info(f"[AI] {chat_id} meme request failed: {e}")
        media = []
    return media[:1] or [("gif", "funny reaction")]


@contextmanager
def _nullcontext():
    yield


_ME_WORDS = ("me", "about me", "мене", "про мене", "меня", "обо мне", "про меня")
_ALL_WORDS = ("", "all", "everything", "усе", "все", "всё")
_forget_asked = {}  # (chat, user, "me"/"all") -> when the bot asked to confirm


def _confirmed(app, message, kind) -> bool:
    """Big forgets need a second [[forget ...]] within 10 minutes; the first one only asks."""
    user = getattr(message, "from_user", None)
    key = (message.chat.id, getattr(user, "id", None), kind)
    now = time.time()
    with _lock:
        asked = _forget_asked.pop(key, 0)
        if now - asked <= 600:
            return True
        _forget_asked[key] = now
    texts = P.FORGET_CONFIRM[kind]
    _send_text(app, message.chat.id, texts.get(P.language_code(), texts["en"]), reply_to=message.id,
               thread_id=getattr(message, "message_thread_id", None))
    return False


def _forget(app, message, what):
    """
    [[forget topic]]: drop that topic from the notes and the recent lines. [[forget me]]: this person's profile;
    [[forget all]]: the chat's memory (only in private or for a bot admin in a group). The big ones ask first
    and can be undone with [[unforget me]] / [[unforget all]] for 30 days.
    """
    chat_id = message.chat.id
    what = (what or "").strip()
    user = getattr(message, "from_user", None)
    admin = user is not None and str(user.id) in {str(x) for x in (_cfg("ADMIN", []) or [])}
    if what.lower().strip(" .!") in _ME_WORDS:
        if user is not None and _confirmed(app, message, "me") and ai_learn.forget_profile(chat_id, user.id):
            logger.info(f"[AI] {chat_id} forgot the profile of {user.id}")
        return
    if what.lower().strip(" .!") in _ALL_WORDS:
        if (chat_id > 0 or admin) and _confirmed(app, message, "all"):
            ai_memory.forget(chat_id)
            ai_learn.forget_chat(chat_id)
            with _lock:
                _history.pop(chat_id, None)
            logger.info(f"[AI] {chat_id} memory wiped (backup kept)")
        return
    words = [w for w in re.findall(r"\w{3,}", what.lower())]
    with _lock:
        hist = _hist(chat_id)
        kept = [i for i in hist if not any(w in i["text"].lower() for w in words)]
        hist.clear()
        hist.extend(kept)
    ai_memory.save_history(chat_id, kept)
    summary = ai_memory.get(chat_id).get("summary") or ""
    if summary:
        raw = ai_client.complete(P.FORGET_SYSTEM, [{"role": "user", "content": P.FORGET.format(summary=summary, what=what)}],
                                 max_tokens=900)
        if raw and raw.strip() != "-":
            ai_memory.set_summary(chat_id, raw.strip())
    logger.info(f"[AI] {chat_id} forgot about: {what[:80]}")


def _send_poll(app, chat_id, arg, thread_id=None):
    """[[poll Question | option | option ...]] (a real Telegram poll, not anonymous)."""
    from pyrogram import types
    parts = [x.strip() for x in arg.split("|") if x.strip()]
    if len(parts) < 3:
        return
    question, options = parts[0][:255], parts[1:11]
    app.send_poll(chat_id, types.FormattedText(text=question),
                  [types.InputPollOption(text=types.FormattedText(text=o[:100])) for o in options],
                  is_anonymous=False, **({"message_thread_id": thread_id} if thread_id else {}))
    _remember(chat_id, _persona_name() or P.YOU, P.POLL.format(question=question, options=" / ".join(options)),
              own=True)


def _may_change(app, message) -> bool:
    from HELPERS.group_helpers import may_change_settings
    return may_change_settings(app, message)


def _run_actions(app, message, actions):
    """Do what the model asked; returns the markers that did not go out (media that could not be sent, and
    reactions / media dropped because memes are off in this chat)."""
    chat_id = message.chat.id
    thread_id = getattr(message, "message_thread_id", None)
    failed = []
    if not _memes_on(chat_id):
        failed = [a[0] for a in actions if a[0] in ("react", "sticker", "gif", "meme")]
        actions = [a for a in actions if a[0] not in ("react", "sticker", "gif", "meme")]
    for name, arg in actions:
        try:
            if name == "react":
                _react(app, chat_id, message.id, arg or "👍")
            elif name == "sticker":
                if not _send_sticker(app, chat_id, arg, reply_to=message.id, thread_id=thread_id):
                    failed.append(name)  # no stickers learned in this chat, or Telegram refused it
            elif name == "gif":
                groups = _shared_groups(app, getattr(getattr(message, "from_user", None), "id", None)) \
                    if chat_id > 0 else ()
                sent = _send_gif(app, chat_id, reply_to=message.id, thread_id=thread_id, query=arg, groups=groups)
                logger.info(f"[AI] {chat_id} gif '{arg}' sent={sent}")
                if not sent:
                    failed.append(name)
            elif name == "meme":
                sent = _send_meme(app, chat_id, arg, reply_to=message.id, thread_id=thread_id)
                logger.info(f"[AI] {chat_id} meme '{arg}' sent={sent}")
                if not sent and not _send_gif(app, chat_id, reply_to=message.id, thread_id=thread_id,
                                              query=(arg or "meme").split("|")[0].strip() or "meme"):
                    failed.append(name)  # bad template or text, and no GIF on the same topic either
            elif name in ("pause", "resume", "skip_site", "allow_site") and chat_id < 0 and not _may_change(app, message):
                logger.info(f"[AI] {chat_id} {name} ignored: only admins change settings here")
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
            elif name in ("trait", "note") and _real_trait(arg):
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
            elif name in ("voice", "circle") and arg:
                _say(app, message, name, arg)
            elif name == "poll" and "|" in (arg or ""):
                _send_poll(app, chat_id, arg, thread_id=thread_id)
            elif name == "dice":
                app.send_dice(chat_id, (arg or "🎲").strip()[:2] or "🎲",
                              **_reply_kwargs(message.id, thread_id))
            elif name == "forget":
                _forget(app, message, arg)
            elif name == "unforget":
                user = getattr(message, "from_user", None)
                if (arg or "").lower().strip(" .!") in _ME_WORDS:
                    done = user is not None and ai_learn.restore_profile(user.id)
                elif chat_id > 0 or (user is not None and _is_admin(user.id)):
                    done = ai_memory.restore(chat_id)
                    with _lock:
                        _history.pop(chat_id, None)
                else:
                    done = False
                logger.info(f"[AI] {chat_id} unforget {arg!r}: {done}")
            elif name in ("rule", "unrule") and arg:
                user = getattr(message, "from_user", None)
                if user is None or not _is_admin(user.id):
                    logger.info(f"[AI] {chat_id} {name} ignored: not from an admin")
                    continue
                rules = list(ai_memory.get(chat_id).get("rules") or [])
                if name == "rule":
                    rules = (rules + [arg[:200]])[-10:]
                else:
                    words = set(re.findall(r"\w{3,}", arg.lower()))
                    rules = [r for r in rules if len(words & set(re.findall(r"\w{3,}", r.lower()))) < max(1, len(words) // 2)]
                ai_memory.set_field(chat_id, "rules", rules)
                logger.info(f"[AI] {chat_id} rules now: {rules}")
            elif name == "agent" and arg:
                url = _URL_RE.search(arg)
                if url and chat_id < 0:
                    from HELPERS import chat_settings
                    asked = getattr(message, "text", None) or getattr(message, "caption", None) or ""
                    if chat_settings.site_skipped(chat_id, url.group(0)) and not _DOWNLOAD_ASK_RE.search(asked):
                        logger.info(f"[AI] {chat_id} agent skipped: {url.group(0)[:80]} is on the skip list")
                        continue
                from HELPERS import agent
                started = agent.start_task(app, message, arg)
                logger.info(f"[AI] {chat_id} agent {arg[:100]!r} started={started}")
        except Exception as e:
            logger.warning(f"[AI] Action {name} failed: {e}")
            if name in ("gif", "meme", "sticker"):
                failed.append(name)
    return failed


# ---------------------------------------------------------------------------
# Bot actions requested by the model
# ---------------------------------------------------------------------------

def _start_tool(app, message, name, arg):
    threading.Thread(target=_tool_job, args=(app, message, name, arg), daemon=True,
                     name=f"ai-tool-{name}").start()


def _history_link_messages(app, chat_id, count):
    with _lock:
        items = [i for i in _hist(chat_id) if i["links"] and i["id"]]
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
    task = P.SUMMARY.format(count=len(metas), lines="\n".join(lines))
    _respond(app, message, task, dedup=False)


# ---------------------------------------------------------------------------
# Incoming group messages
# ---------------------------------------------------------------------------

def _stale(message) -> bool:
    """
    A message from before the bot (re)started: Telegram delivers what was missed all at once. Such messages
    are remembered as context, but answering a dozen old messages at once is not what a person does.
    """
    date = getattr(message, "date", None)
    try:
        return date is not None and time.time() - date.timestamp() > float(_cfg("AI_STALE_SECONDS", 180) or 180)
    except Exception:
        return False


def _bot_id(app):
    return getattr(getattr(app, "me", None), "id", None)


def _name_patterns(chat_id):
    """Persona names, nicknames the chat gave it, and their declined forms (Ann -> Anna, Annie...)."""
    names = _persona_names() + list(ai_memory.get(chat_id).get("nicknames") or [])
    stems = set()
    for name in names:
        for word in re.findall(r"\w+", name.lower()):
            if len(word) >= 4:
                stems.add(word[:-2] if len(word) >= 6 else word)
    return [re.compile(r"(?<!\w)" + re.escape(stem) + r"\w{0,4}(?!\w)", re.IGNORECASE) for stem in stems]


def _answers_bot(app, message, text) -> bool:
    """The latest line in the chat is the bot's, a few minutes old, and this message talks to nobody else."""
    chat_id = message.chat.id
    with _lock:
        items = list(_hist(chat_id))
    previous = items[-2] if len(items) >= 2 else None  # [-1] is this message
    if not previous or not previous.get("own") or time.time() - float(previous.get("at") or 0) > 180:
        return False
    return not _addressed_to_someone_else(app, message, text)


def _replies_to_own_media(app, message) -> bool:
    """A reply to a video/file the bot posted (a download): people discuss the video, not talk to the bot."""
    reply = getattr(message, "reply_to_message", None)
    sender = getattr(reply, "from_user", None) if reply else None
    if sender is None or not (getattr(sender, "is_self", False) or sender.id == _bot_id(app)):
        return False
    return any(getattr(reply, kind, None) for kind in ("video", "document", "animation", "audio", "photo"))


def _is_addressed(app, message, text) -> bool:
    bot_name = (_cfg("BOT_NAME", "") or "").lstrip("@").lower()
    if bot_name and f"@{bot_name}" in (text or "").lower():
        return True
    low = (text or "").lower()
    if any(name.lower() in low for name in _persona_names()):
        return True
    if any(p.search(low) for p in _name_patterns(message.chat.id)):
        return True
    reply = getattr(message, "reply_to_message", None)
    sender = getattr(reply, "from_user", None) if reply else None
    if sender is not None:
        bot_id = _bot_id(app)
        if (getattr(sender, "is_self", False) or (bot_id and sender.id == bot_id)) and not _replies_to_own_media(app, message):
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
    # "Max, ..." : starts with the name of someone from the chat
    first = (re.split(r"[\s,!?.:]+", (text or "").strip(), maxsplit=1) or [""])[0].lower()
    if len(first) >= 3:
        with _lock:
            names = {i["author"].split()[0].lower() for i in _hist(message.chat.id) if not i.get("own")}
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
# Memory: when a conversation calms down (AI_SUMMARY_IDLE_MINUTES without messages), or after
# AI_SUMMARY_EVERY messages, the model folds what happened into the chat's summary and may write a trait
# ---------------------------------------------------------------------------

_summarizing = set()


def _real_trait(text) -> bool:
    """The model sometimes copies the example instead of writing a trait."""
    low = (text or "").strip().lower().strip(".")
    return len(low) >= 8 and low not in {"one line", "text", "trait", "the trait", "one line trait", "..."} \
        and not low.startswith(("one line", "<", "["))


def _maybe_summarize(chat_id):
    every = int(_cfg("AI_SUMMARY_EVERY", 30) or 0)
    if every > 0 and ai_memory.get(chat_id).get("pending", 0) >= every:
        _summarize_later(chat_id)


def _summarize_later(chat_id):
    with _lock:
        if chat_id in _summarizing:
            return
        _summarizing.add(chat_id)
    _executor.submit(_summary_memory_job, chat_id)


def _summary_memory_job(chat_id):
    from HELPERS import persona_store
    try:
        if not _chat_on(chat_id):
            return
        memory = ai_memory.get(chat_id)
        pending = int(memory.get("pending", 0))
        with _lock:
            items = list(_hist(chat_id))[-max(1, pending):]
        if not items:
            return
        lines = "\n".join((P.YOU + " " if i.get("own") else "") + f"{i['author']}: {i['text'][:300]}" for i in items)
        names = ", ".join(_persona_names() + list(memory.get("nicknames") or [])) or "-"
        task = P.REMEMBER.format(summary=memory.get("summary") or P.NOTHING_YET, lines=lines, names=names,
                                 language=P.language_name(), private=P.REMEMBER_PRIVATE if chat_id > 0 else "")
        character = persona_store.get_text() or ""
        raw = ai_client.complete(P.REMEMBER_SYSTEM.format(character=character[-3000:]),
                                 [{"role": "user", "content": task}], max_tokens=900)
        if not raw:
            return
        summary = _MARKER_RE.sub("", raw).strip()
        actions = [(n.lower(), a.strip()) for n, a in _MARKER_RE.findall(raw)]
        nicknames = [a for n, a in actions if n == "nickname" and 2 <= len(a) <= 30][:2]
        if summary and summary != "-":
            ai_memory.set_summary(chat_id, summary, nicknames)
            logger.info(f"[AI] {chat_id} memory updated ({len(summary)} chars, {pending} new messages)")
        for name, arg in actions:
            if name in ("trait", "note") and _real_trait(arg) and chat_id < 0:
                logger.info(f"[AI] {chat_id} trait: {arg[:200]}")
                persona_store.add_trait(arg)
                break
    except Exception as e:
        logger.warning(f"[AI] memory update failed: {e}")
    finally:
        with _lock:
            _summarizing.discard(chat_id)


ai_memory.on_idle(_summarize_later)


# ---------------------------------------------------------------------------
# Sleep time: during a long silence the memory is reworked in the background (lore), so answering costs nothing
# ---------------------------------------------------------------------------

_LORE_LINE_RE = re.compile(r"^\s*[-*]?\s*([^|\n]{2,80})\|\s*(.{8,400})$")


def parse_lore(raw, limit):
    entries = []
    for line in (raw or "").splitlines():
        match = _LORE_LINE_RE.match(line)
        if not match:
            continue
        keys = list(dict.fromkeys(k.strip().lower() for k in match.group(1).split(",") if 2 < len(k.strip()) <= 40))[:4]
        if keys:
            entries.append({"keys": keys, "text": match.group(2).strip()})
    return entries[:limit]


def _sleep_job(chat_id):
    try:
        if not _chat_on(chat_id) or not ai_client.budget_ok(0.3):
            return
        memory = ai_memory.get(chat_id)
        if memory.get("pending", 0) >= int(_cfg("AI_SUMMARY_MIN_MESSAGES", 6) or 6):
            _summary_memory_job(chat_id)  # notes first, lore from the fresh notes
            memory = ai_memory.get(chat_id)
        with _lock:
            items = list(_hist(chat_id))[-40:]
        if not items:
            return
        limit = int(_cfg("AI_LORE_MAX", 30) or 30)
        entries = "\n".join(f"{', '.join(e.get('keys') or [])} | {e.get('text')}" for e in memory.get("lore") or []) or "-"
        lines = "\n".join((P.YOU + " " if i.get("own") else "") + f"{i['author']}: {i['text'][:300]}" for i in items)
        raw = ai_client.complete(P.LORE_SYSTEM, [{"role": "user", "content": P.LORE_TASK.format(
            entries=entries, summary=memory.get("summary") or P.NOTHING_YET, lines=lines,
            language=P.language_name(), limit=limit)}], max_tokens=1200)
        if not raw or raw.strip() == "-":
            return
        lore = parse_lore(raw, limit)
        if lore:
            ai_memory.set_lore(chat_id, lore)
            logger.info(f"[AI] {chat_id} sleep time: {len(lore)} lore entries")
    except Exception as e:
        logger.warning(f"[AI] sleep time failed: {e}")


def _sleep_later(chat_id):
    if str(_cfg("AI_LORE", "on")).lower() not in ("off", "0", "false", "no"):
        _executor.submit(_sleep_job, chat_id)


ai_memory.on_sleep(_sleep_later)


# ---------------------------------------------------------------------------
# Talking first after a silence (AI_PROACTIVE_HOURS)
# ---------------------------------------------------------------------------

_app_ref = None
_proactive_checked = {}  # group -> last check time


def _proactive_tick():
    app = _app_ref
    hours = float(_cfg("AI_PROACTIVE_HOURS", 3) or 0)
    if app is None or hours <= 0 or _quiet_hours():
        return
    window = re.match(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$", str(_cfg("AI_PROACTIVE_WINDOW", "10-23")))
    if window and not int(window.group(1)) <= time.localtime().tm_hour < int(window.group(2)):
        return  # people sleep at night
    from HELPERS import state_store
    from HELPERS.group_helpers import paused_until
    now = time.time()
    for group in _cfg("ALLOWED_GROUP", []) or []:
        try:
            group = int(group)
        except (TypeError, ValueError):
            continue
        if now - _proactive_checked.get(group, 0) < 600:
            continue
        _proactive_checked[group] = now
        if not _chat_on(group) or paused_until(group) is not None or has_jobs(group):
            continue
        with _lock:
            items = list(_hist(group))
        if not items or items[-1].get("own"):
            continue  # the persona's own line is the latest: do not talk to an empty room twice
        silent = now - float(items[-1].get("at") or 0)
        own_at = max((float(i.get("at") or 0) for i in items if i.get("own")), default=0)
        last_first = float(state_store.kv_get(f"ai_proactive:{group}", 0) or 0)
        if silent < hours * 3600 or silent > 3 * 86400 or now - last_first < 2 * hours * 3600 or now - own_at < hours * 3600:
            continue
        if random.random() > 0.5 or not ai_client.budget_ok(0.3):
            continue  # not every time: a person does not either
        state_store.kv_set(f"ai_proactive:{group}", now)
        logger.info(f"[AI] {group} talks first after {silent / 3600:.1f} h of silence")
        message = _proactive_message(app, group)
        if message is not None:
            _executor.submit(_respond, app, message, P.PROACTIVE.format(hours=f"{silent / 3600:.0f} h"), False)


def _proactive_message(app, group):
    """A stand-in for "the latest message" that _respond needs: the chat itself, nobody to reply to."""
    try:
        from types import SimpleNamespace
        chat = SimpleNamespace(id=group, type=None, title=ai_memory.get(group).get("title") or "")
        return SimpleNamespace(chat=chat, id=None, message_thread_id=None, from_user=None, text="", caption="",
                               reply_to_message=None)
    except Exception:
        return None


ai_memory.on_tick(_proactive_tick)


def observe_group_message(app, message, text=None, source="text"):
    global _app_ref
    _app_ref = app
    """
    Every text (or transcribed voice) message in an allowed group goes through here before the
    downloader: it is remembered for context and the bot answers when addressed or in a conversation.
    """
    chat_id = getattr(message.chat, "id", None)
    if getattr(getattr(message, "from_user", None), "is_self", False):
        return  # its own message coming back after a reconnect: already noted as its own when sent
    text = (text if text is not None else (getattr(message, "text", None) or getattr(message, "caption", None) or "")).strip()
    if not text or not _allowed_chat(chat_id):
        return
    title = getattr(message.chat, "title", None)
    if title:
        ai_memory.set_field(chat_id, "title", title)
    label = P.VOICE + text if source == "voice" else text
    _remember(chat_id, _author(message), _reply_context(app, message) + label, message.id,
              user_id=getattr(getattr(message, "from_user", None), "id", None), raw=text)
    if not _chat_on(chat_id) or text.startswith("/") or _stale(message):
        return

    author = _author(message)
    link = _URL_RE.search(text)
    has_link = bool(link)
    link_only = has_link and len(_URL_RE.sub("", text).strip()) < 4  # just a link: for the downloader
    from HELPERS.group_helpers import paused_until
    pause = paused_until(chat_id)
    # Named, mentioned or a reply to its words: the bot answers for sure (and thinks first).
    addressed = _is_addressed(app, message, text)
    # Maybe meant for it: right after its own line, the person it is talking with, or a reply to a video it
    # posted. It may stay silent then: people often go on talking to each other.
    maybe = not addressed and not link_only and not _addressed_to_someone_else(app, message, text) and (
        _in_dialog_with(chat_id, message) or _answers_bot(app, message, text) or _replies_to_own_media(app, message))
    if not addressed and not maybe:  # a reply also addressed to the persona is answered below, not looked at twice
        _hype_reply(app, message)
    if maybe and pause is None and _can_reply(chat_id, spontaneous=False):
        _open_conversation(chat_id)
        task = P.MAYBE_FOR_YOU.format(author=author, status=P.LINK_AUTO if has_link else "")
        _executor.submit(_respond, app, message, task, True)
        return
    if addressed:
        _open_conversation(chat_id)
        _set_dialog(chat_id, message)
        if _can_reply(chat_id, spontaneous=False):
            if pause is not None:
                when = P.UNTIL_CALLED if not pause else P.UNTIL.format(time=time.strftime("%H:%M", time.localtime(pause)))
                status = P.ON_BREAK.format(when=when)
            else:
                from HELPERS.group_helpers import links_enabled
                if not has_link:
                    status = ""
                elif links_enabled(chat_id):
                    status = P.LINK_AUTO
                else:
                    status = P.LINK_OTHER_BOT
            from HELPERS import chat_settings
            skipped = chat_settings.get(chat_id, "skip_sites") or []
            if link and chat_settings.site_skipped(chat_id, link.group(0)):
                status = P.LINK_SKIPPED
            elif skipped and P.words("sites").search(text) and any(
                    site.split(".")[0][:4].lower() in text.lower() for site in skipped):
                status += P.SITES_SKIPPED.format(sites=", ".join(skipped))
            task = P.ADDRESSED.format(author=author, status=status)
            watch = _link_to_watch(chat_id, message, link)
            if link and not watch and status == P.LINK_AUTO and _link_watch_on():
                # this bot downloads it anyway: answer once the file is here, looking at that file
                with _lock:
                    _asked_about_download[(chat_id, message.id)] = (task, link.group(0), time.time())
                logger.info(f"[AI] {chat_id} asked about a link it downloads: answering after the download")
                threading.Timer(float(_cfg("AI_ASKED_DOWNLOAD_WAIT", 600) or 600), _asked_download_late,
                                (app, message)).start()
            elif watch:
                _watch_executor.submit(_watch_and_respond, app, message, task, watch)
            else:
                _executor.submit(_respond, app, message, task, True, False, True, True)
        return
    if pause is not None:
        return  # on a break: quiet unless addressed directly
    if (_in_conversation(chat_id) and not link_only and not _addressed_to_someone_else(app, message, text)
            and _conversation_cooldown_ok(chat_id)):
        task = P.CONVERSATION.format(author=author, link=P.CONVERSATION_LINK if has_link else "")
        _executor.submit(_respond, app, message, task, False)
        return
    # Otherwise the bot is a person with the chat open now and then: it may glance at it later
    if not link_only:
        _maybe_glance(app, message)


# ---------------------------------------------------------------------------
# Glances: like a person in the chat, the bot reads it now and then, not on every message
# ---------------------------------------------------------------------------
#
# Every message not meant for the bot is a chance that it "picks up the phone". The chance grows with
# its attention (it talked recently, the chat is busy) and with how much piled up unread. Then it
# waits a human while (AI_GLANCE_DELAY, shorter when attentive), reads everything new at once and
# usually just reads on; sometimes it reacts, drops a GIF or a line, maybe to an older message.
# No glances in AI_QUIET_HOURS (e.g. "1-8"), on a smoke break, or with AI off.

_glances = {}   # chat_id -> latest message while a glance is pending
_unread = {}    # chat_id -> messages since the last glance
_activity = {}  # chat_id -> deque of message times


def _quiet_hours() -> bool:
    raw = str(_cfg("AI_QUIET_HOURS", "") or "")
    match = re.match(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$", raw)
    if not match:
        return False
    start, end = int(match.group(1)), int(match.group(2))
    hour = time.localtime().tm_hour
    return start <= hour < end if start <= end else (hour >= start or hour < end)


def _attention(chat_id) -> float:
    """0..1: how much the bot is "in" the chat right now."""
    now = time.time()
    with _lock:
        since_own = now - _last_reply_at.get(chat_id, 0)
        times = _activity.setdefault(chat_id, deque(maxlen=50))
        recent = sum(1 for t in times if now - t < 300)
    talked = max(0.0, 1 - since_own / 900)       # fades over 15 minutes after its own message
    busy = min(1.0, recent / 12)                  # a dozen messages in 5 minutes = lively chat
    return max(talked, busy * 0.7)


def _maybe_glance(app, message):
    chat_id = message.chat.id
    if not _chat_on(chat_id) or _quiet_hours():
        return
    base = float(_tune(chat_id, "react", _cfg("AI_REACT_PROBABILITY", 0.1)) or 0)
    if base <= 0:
        return
    with _lock:
        _activity.setdefault(chat_id, deque(maxlen=50)).append(time.time())
        _unread[chat_id] = _unread.get(chat_id, 0) + 1
        if chat_id in _glances:
            _glances[chat_id] = message
            return
        unread = _unread[chat_id]
    attention = _attention(chat_id)
    if not ai_learn.should_glance(base, attention, unread, False):
        return
    low, high = (float(x) for x in (str(_cfg("AI_GLANCE_DELAY", "20-150")).split("-") + ["150"])[:2])
    delay = random.uniform(low, high) / (1 + attention)
    with _lock:
        _glances[chat_id] = message
    timer = threading.Timer(delay, _glance, args=(app, chat_id))
    timer.daemon = True
    timer.start()


def _glance(app, chat_id):
    from HELPERS.group_helpers import paused_until
    with _lock:
        message = _glances.pop(chat_id, None)
        count = _unread.pop(chat_id, 0)
        last = len(_history.get(chat_id) or [])
    if message is None or not _chat_on(chat_id) or paused_until(chat_id) is not None or _in_conversation(chat_id):
        return
    text_ok = _can_reply(chat_id, spontaneous=True)
    if not text_ok and not _memes_on(chat_id):
        return
    task = P.GLANCE.format(count=max(1, count), last=last)
    logger.info(f"[AI] {chat_id} glance at {count} new message(s)")
    _executor.submit(_respond, app, message, task, False, False, text_ok)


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


def observe_private_message(app, message, text=None) -> bool:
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
    voice = text is not None
    text = (text if voice else (getattr(message, "text", None) or getattr(message, "caption", None) or "")).strip()
    if not text or text.startswith("/"):
        return False
    author = _author(message)
    _remember(chat_id, author, _reply_context(app, message) + (P.VOICE + text if voice else text), message.id,
              user_id=user.id, raw=text)
    if _stale(message):
        return True
    task = P.PRIVATE.format(author=author)
    _executor.submit(_private_job, app, message, task)
    return True


def _private_job(app, message, task):
    """
    In private the persona knows every group this person is in: its notes about each, the latest talk of the
    liveliest one, the lore and what it thinks of the people this person names.
    """
    groups = _shared_groups(app, getattr(getattr(message, "from_user", None), "id", None))[:4]
    context = ""
    if groups:
        titles = {g: ai_memory.get(g).get("title") or str(g) for g in groups}
        notes = "".join(P.GROUP_NOTES.format(title=titles[g], summary=(ai_memory.get(g).get("summary") or P.NOTHING_YET)
                                             .strip()[:700 if len(groups) > 1 else 2000]) for g in groups)
        liveliest = max(groups, key=lambda g: float(ai_memory.get(g).get("last_at") or 0))
        latest = P.GROUP_LATEST.format(title=titles[liveliest], transcript=_transcript(
            liveliest, int(_cfg("AI_GROUP_CONTEXT_MESSAGES", 12) or 12)))
        asked = getattr(message, "text", None) or getattr(message, "caption", None) or ""
        context = P.GROUPS_CONTEXT.format(groups=notes) + latest + ai_learn.profiles_about(asked, groups, titles)
    _respond(app, message, task, False, must=True, context=context, lore_from=tuple(groups))


def observe_media(app, message):
    """
    Photos, videos, stickers and GIFs people send: remembered with what is on them (ai_vision), stickers and
    GIFs also as material the bot can reuse; answered when addressed or in a conversation.
    """
    chat_id = getattr(message.chat, "id", None)
    if not _allowed_chat(chat_id):
        return
    sticker = getattr(message, "sticker", None)
    animation = getattr(message, "animation", None)
    if sticker is not None or animation is not None:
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
    caption = (getattr(message, "caption", None) or "").strip()
    _remember(chat_id, _author(message), _reply_context(app, message) + _media_label(message) + (" " + caption if caption else ""),
              message.id, user_id=getattr(getattr(message, "from_user", None), "id", None), raw=caption or None)
    from HELPERS.group_helpers import paused_until
    addressed = bool(caption) and _is_addressed(app, message, caption)
    answer = _chat_on(chat_id) and not _stale(message) and (addressed or (_in_conversation(chat_id) and paused_until(chat_id) is None)) \
        and _can_reply(chat_id, spontaneous=False)
    _executor.submit(_media_job, app, message, answer, addressed)
    if not answer and caption and not _URL_RE.search(caption):
        _maybe_glance(app, message)


def _media_job(app, message, answer, addressed):
    """Look at the picture first (so the answer knows what it is), then answer if it should."""
    from HELPERS import ai_vision
    chat_id = message.chat.id
    desc = ai_vision.describe(app, message, force=answer)
    if desc:
        media = getattr(message, "sticker", None) or getattr(message, "animation", None)
        if media is not None:
            with _lock:
                _pool_desc[media.file_id] = desc
            _save_pools(chat_id)
        _set_history_text(chat_id, message.id, _media_label(message))
    if answer:
        task = (P.ADDRESSED.format(author=_author(message), status="") if addressed
                else P.MEDIA.format(author=_author(message)))
        _respond(app, message, task, True, False, True, addressed)


def _set_history_text(chat_id, message_id, label):
    """Put the fresh picture label in place of the bare one in the remembered line."""
    with _lock:
        for item in reversed(_hist(chat_id)):
            if item.get("id") == message_id:
                for bare in ("[photo]", "[gif]", "[video", "[sticker"):
                    at = item["text"].rfind(bare)
                    if at >= 0:
                        close = item["text"].find("]", at)
                        item["text"] = (item["text"][:at] + label + item["text"][close + 1:])[:500]
                        break
                break
        items = list(_hist(chat_id))
    ai_memory.save_history(chat_id, items)


def observe_private_media(app, message) -> bool:
    """A photo, sticker or GIF in a private chat with the persona: looked at and answered."""
    user = getattr(message, "from_user", None)
    chat_id = message.chat.id
    if not user or not ai_enabled() or not _private_allowed(user.id):
        return False
    from HELPERS import chat_settings
    if not chat_settings.get(chat_id, "ai"):
        return False
    caption = (getattr(message, "caption", None) or "").strip()
    _remember(chat_id, _author(message), _reply_context(app, message) + _media_label(message) + (" " + caption if caption else ""),
              message.id, user_id=user.id, raw=caption or None)

    def job():
        from HELPERS import ai_vision
        if ai_vision.describe(app, message, force=True):
            _set_history_text(chat_id, message.id, _media_label(message))
        _private_job(app, message, P.PRIVATE.format(author=_author(message)))
    _executor.submit(job)
    return True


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


_asked_about_download = {}  # (chat id, message id) -> (task, url, when): answer after this bot's download


def _asked_download_late(app, message):
    """The download never reported back (it was answered from the cache before the question was noted,
    or it hangs): look at the video the other way rather than leave the question unanswered."""
    with _lock:
        asked = _asked_about_download.pop((message.chat.id, message.id), None)
    if asked:
        logger.info(f"[AI] {message.chat.id} no download report for {message.id}: watching the link instead")
        _watch_executor.submit(_watch_and_respond, app, message, asked[0], asked[1])


def remember_video(message, info_dict):
    """Store metadata of a video being sent in reply to `message` (called from the downloader)."""
    try:
        chat_id = message.chat.id
        if not _chat_on(chat_id) or not _allowed_chat(chat_id) or not isinstance(info_dict, dict):
            return
        meta = _compact_metadata(info_dict)
        # decide now whether to comment: the file is still on disk, so cut frames and the first seconds of sound
        probability = float(_tune(chat_id, "comment", _cfg("AI_COMMENT_PROBABILITY", 0.3)) or 0)
        with _lock:
            asked = (chat_id, message.id) in _asked_about_download
        if asked or (random.random() < probability and _can_reply(chat_id, spontaneous=True)):
            meta["_comment"] = True
            path = _downloaded_path(info_dict)
            if path:
                import tempfile
                from HELPERS import ai_vision
                folder = tempfile.mkdtemp(prefix="vid-")
                samples = ai_vision.video_samples(path, folder, info_dict.get("duration") or 0)
                if samples:
                    meta["_samples"] = samples
                    meta["_folder"] = folder
        with _lock:
            _pending_videos[(chat_id, message.id)] = meta
            _video_meta[(chat_id, message.id)] = meta
            while len(_video_meta) > 200:
                _video_meta.pop(next(iter(_video_meta)))
            if len(_pending_videos) > 50:
                _pending_videos.pop(next(iter(_pending_videos)))
    except Exception as e:
        logger.debug(f"[AI] remember_video failed: {e}")


def _downloaded_path(info_dict):
    hints = [info_dict.get("_filename"), info_dict.get("filepath")]
    hints += [d.get("filepath") or d.get("_filename") for d in info_dict.get("requested_downloads") or []]
    return next((h for h in hints if h and os.path.isfile(h)), None)


def _answer_about_download(app, message, asked, meta):
    """The answer to "what do you think of this" about a video this bot just downloaded: from a contact
    sheet of frames and the sound of that file, no second download."""
    import shutil
    from HELPERS import ai_vision
    task, url, _ = asked
    meta = dict(meta)
    samples, folder = meta.pop("_samples", None), meta.pop("_folder", None)
    meta = {k: v for k, v in meta.items() if not k.startswith("_")}
    try:
        with typing(app, message.chat.id, getattr(message, "message_thread_id", None)):
            meta.update(ai_vision.analyze_samples(samples, meta.get("title") or ""))
        if meta.get("frames") or meta.get("speech"):
            _note_watched(message.chat.id, message.id, meta)
            _link_store(_link_key(url), dict(meta, _watched=True))
        _respond(app, message, task + P.LINK_WATCHED.format(meta=json.dumps(meta, ensure_ascii=False)[:2500]),
                 True, False, True, True)
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)


def _comment_job(app, message, meta):
    import shutil
    from HELPERS import ai_vision
    meta = dict(meta)
    samples, folder = meta.pop("_samples", None), meta.pop("_folder", None)
    meta.pop("_comment", None)
    try:
        if samples:
            meta.update(ai_vision.analyze_samples(samples, meta.get("title") or ""))
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)
    task = P.COMMENT.format(author=_author(message), meta=json.dumps(meta, ensure_ascii=False)[:3000])
    _respond(app, message, task, dedup=False)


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
                    if meta and state is not None:  # part of a batch: one summary later, no samples needed
                        if meta.get("_folder"):
                            import shutil
                            shutil.rmtree(meta["_folder"], ignore_errors=True)
                        state["metas"].append({k: v for k, v in meta.items() if not k.startswith("_")})
                        meta = None
                    asked = _asked_about_download.pop((chat_id, message.id), None)
                if asked:  # someone asked about this video: the answer, from the file just sent
                    if meta and meta.get("_folder") and meta.get("_samples"):
                        _watch_executor.submit(_answer_about_download, app, message, asked, meta)
                    else:  # not downloaded here (cached, failed): look at it the other way
                        if meta and meta.get("_folder"):
                            import shutil
                            shutil.rmtree(meta["_folder"], ignore_errors=True)
                        _watch_executor.submit(_watch_and_respond, app, message, asked[0], asked[1])
                elif meta and meta.get("_comment") and _chat_on(chat_id):
                    _watch_executor.submit(_comment_job, app, message, meta)
                elif meta and meta.get("_folder"):
                    import shutil
                    shutil.rmtree(meta["_folder"], ignore_errors=True)
            except Exception as e:
                logger.debug(f"[AI] after_video hook failed: {e}")
    return wrapper


# ---------------------------------------------------------------------------
# Replies: the message someone answers is context for the persona
# ---------------------------------------------------------------------------

def _media_label(msg) -> str:
    """'[photo: what is on it]' when the picture was seen before, '[photo]' otherwise (never asks the model)."""
    from HELPERS import ai_vision
    media = next((getattr(msg, a, None) for a in ("photo", "sticker", "animation", "video", "video_note")
                  if getattr(msg, a, None) is not None), None)
    return _label(_plain_media_label(msg), ai_vision.cached(getattr(media, "file_unique_id", None)))


def _plain_media_label(msg) -> str:
    video = getattr(msg, "video", None) or getattr(msg, "video_note", None)
    if video is not None:
        name = getattr(video, "file_name", None)
        return P.MEDIA_VIDEO.format(seconds=getattr(video, "duration", 0) or 0) + (f" {name}" if name else "")
    for attr, label in (("photo", P.MEDIA_PHOTO), ("voice", P.MEDIA_VOICE), ("audio", P.MEDIA_AUDIO),
                        ("animation", P.GIF), ("document", P.MEDIA_FILE)):
        if getattr(msg, attr, None) is not None:
            return label
    sticker = getattr(msg, "sticker", None)
    if sticker is not None:
        return P.STICKER.format(emoji=getattr(sticker, "emoji", "") or "").replace(" ]", "]")
    return ""


def _reply_context(app, message) -> str:
    """'[reply to Ann: text / video 0:31, "title" by uploader] ' for a reply, '' otherwise."""
    reply = getattr(message, "reply_to_message", None)
    if reply is None or getattr(reply, "service", None) or getattr(reply, "forum_topic_created", None):
        return ""
    try:
        sender = getattr(reply, "from_user", None)
        own = sender is not None and (getattr(sender, "is_self", False) or sender.id == _bot_id(app))
        author = (_persona_name() or P.YOU) if own else _author(reply)
        quote = getattr(getattr(message, "quote", None), "text", None)
        quoted = P.QUOTED.format(text=str(quote)[:200]) if quote else (
            getattr(reply, "text", None) or getattr(reply, "caption", None) or "")[:200]
        parts = [x for x in (_media_label(reply), quoted) if x]
        # a video the bot sent answers the link message: its metadata was kept
        chat_id = message.chat.id
        with _lock:
            meta = _video_meta.get((chat_id, reply.id)) or _video_meta.get((chat_id, getattr(reply, "reply_to_message_id", None)))
        if meta:
            parts.append(json.dumps({k: meta.get(k) for k in ("title", "uploader", "description") if meta.get(k)},
                                    ensure_ascii=False)[:400])
        return P.REPLY_CONTEXT.format(author=author, content=" / ".join(parts) or "...") + " "
    except Exception as e:
        logger.debug(f"[AI] reply context failed: {e}")
        return ""


# ---------------------------------------------------------------------------
# Links the bot does not download here: a word about them instead
# ---------------------------------------------------------------------------

def _link_metadata(url: str, folder: str = None) -> dict:
    """What yt-dlp knows about a link. With `folder`, also fetch a small copy of the video there and
    look at it (frames and speech), so the persona can talk about a video another bot posts."""
    cookie_copy = None
    try:
        import yt_dlp
        opts = {"quiet": True, "no_warnings": True, "skip_download": True, "socket_timeout": 20,
                "extract_flat": "in_playlist", "noplaylist": True}
        cookie = _link_cookiefile(url)
        if cookie:
            # yt-dlp writes the cookie jar back when done: a private copy keeps the downloads' file intact
            import shutil
            import tempfile
            fd, cookie_copy = tempfile.mkstemp(prefix="ai-cookies-", suffix=".txt")
            os.close(fd)
            shutil.copyfile(cookie, cookie_copy)
            opts["cookiefile"] = cookie_copy
        if folder:
            from HELPERS import ai_vision
            max_mb = int(getattr(Config, "AI_VIDEO_MAX_MB", 100) or 100)
            opts.update({"skip_download": False, "extract_flat": False,
                         "noprogress": True, # a small copy with sound; YouTube often has no joined small file, then a low video + audio merged
                         "format": "worst[ext=mp4][vcodec!=none][acodec!=none]/b[height<=480]/"
                                   "bv*[height<=480]+ba/bv*+ba/b/worst",
                         "merge_output_format": "mp4",
                         "max_filesize": max_mb * 1024 * 1024, "outtmpl": os.path.join(folder, "v.%(ext)s"),
                         "match_filter": yt_dlp.utils.match_filter_func("duration <? 1800")})
            if ai_vision._ffmpeg():
                opts["ffmpeg_location"] = ai_vision._ffmpeg()
        key = _link_key(url)
        known = _link_cached(key)
        if known and (known.get("_watched") or not folder):
            logger.info(f"[AI] {url[:80]} seen before, cached")
            return {k: v for k, v in known.items() if not k.startswith("_")}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            meta = _compact_metadata(info or {})
            ident = f"link:{(info or {}).get('extractor_key', '')}:{(info or {}).get('id', '')}" if (info or {}).get("id") else ""
            same = _link_cached(ident) if ident else None
            if same and (same.get("_watched") or not folder):  # the same video under another link
                _link_store(key, same)
                return {k: v for k, v in same.items() if not k.startswith("_")}
            if folder:
                info = ydl.process_ie_result(info, download=True)
        path = _downloaded_path(info or {}) if folder else None
        if path:
            from HELPERS import ai_vision
            samples = ai_vision.video_samples(path, folder, (info or {}).get("duration") or 0)
            if samples:
                meta.update(ai_vision.analyze_samples(samples, meta.get("title") or ""))
            logger.info(f"[AI] watched {url[:80]}: {', '.join(k for k in ('frames', 'speech') if meta.get(k)) or 'nothing usable'}")
        stored = dict(meta, _watched=bool(path))
        for k in filter(None, (key, ident)):
            _link_store(k, stored)
        return meta
    except Exception as e:
        logger.info(f"[AI] no metadata for {url[:80]}: {str(e).splitlines()[0][:150]}")
        if folder:  # could not watch it: at least what is known about it (title, description)
            return _link_metadata(url)
        return {}
    finally:
        if cookie_copy:
            try:
                os.remove(cookie_copy)
            except OSError:
                pass


_cookie_copy = {}


_COOKIE_SERVICES = (("instagram", ("instagram.com", "instagr.am")), ("tiktok", ("tiktok.com",)),
                    ("twitter", ("twitter.com", "x.com")), ("facebook", ("facebook.com", "fb.com", "fb.watch")),
                    ("vk", ("vk.com", "vkvideo.ru")), ("youtube", ("youtube.com", "youtu.be")))


def _link_cookiefile(url=""):
    """The same cookies downloads use: <SITE>_COOKIE_URL (an http(s) URL or a file path of a Netscape
    cookie file, best from a spare account), else the bot's default cookie file. Some posts (age or
    region limited) are shown only to a logged-in account."""
    host = (re.findall(r"https?://([^/\s]+)", url or "") or [""])[0].lower()
    src = ""
    for service, domains in _COOKIE_SERVICES:
        if any(host == d or host.endswith("." + d) for d in domains):
            src = str(getattr(Config, f"{service.upper()}_COOKIE_URL", "") or "").strip()
            break
    if src.lower().startswith(("http://", "https://")):
        path, at = _cookie_copy.get(src, ("", 0))
        if time.time() - at > 3600:  # fetched (or failed) at most once an hour
            _cookie_copy[src] = (path, time.time())
            try:
                import tempfile
                import requests
                r = requests.get(src, timeout=10)
                if r.ok and len(r.content) > 100:
                    path = path or os.path.join(tempfile.gettempdir(), f"ai_cookies_{len(_cookie_copy)}.txt")
                    with open(path, "wb") as f:
                        f.write(r.content)
                    _cookie_copy[src] = (path, time.time())
            except Exception as e:
                logger.info(f"[AI] cookies for {src.split('/')[2] if '//' in src else src} not fetched: {str(e)[:120]}")
        src = path
    for cookie in (src, getattr(Config, "COOKIE_FILE_PATH", "")):
        if cookie and os.path.isfile(cookie) and os.path.getsize(cookie) > 1000:
            return cookie
    return None


def _link_key(url: str) -> str:
    """The same video shared twice gets one key: the share tokens after "?" are dropped (kept for YouTube's ?v=)."""
    url = url.strip().rstrip("/")
    base, _, query = url.partition("?")
    if "youtu" in base and query:
        v = re.search(r"(?:^|&)v=([\w-]+)", query)
        base += f"?v={v.group(1)}" if v else ""
    host, _, path = re.sub(r"^https?://(www\.|m\.)?", "", base, flags=re.I).partition("/")
    return f"link:{host.lower()}/{path}"  # ids in the path are case-sensitive


def _link_cached(key):
    from HELPERS import ai_vision
    try:
        raw = ai_vision.cached(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def _link_store(key, meta, limit=6000):
    """Cache what is known about a link. Too long: the long fields are trimmed (never the JSON itself,
    a cut JSON cannot be read back)."""
    from HELPERS import ai_vision
    meta = dict(meta)
    raw = json.dumps(meta, ensure_ascii=False)
    for size in (1500, 800, 400, 200, 80):
        if len(raw) <= limit:
            break
        for k, v in list(meta.items()):
            if isinstance(v, str) and len(v) > size:
                meta[k] = v[:size]
            elif isinstance(v, list):
                meta[k] = [x[:size] if isinstance(x, str) else x for x in v[:max(3, size // 50)]]
        raw = json.dumps(meta, ensure_ascii=False)
    if len(raw) > limit:  # still too long: keep only the short fields
        meta = {k: v for k, v in meta.items() if not isinstance(v, (str, list, dict)) or len(json.dumps(v)) < 200}
        raw = json.dumps(meta, ensure_ascii=False)
    ai_vision._store(key, "link", raw)


def _link_watch_on():
    return str(_cfg("AI_LINK_WATCH", "on")).lower() not in ("off", "0", "false", "no")


_link_misses = {}  # chat id -> skipped links in a row the persona said nothing about


def _watch(url) -> dict:
    import shutil
    import tempfile
    folder = tempfile.mkdtemp(prefix="link-") if _link_watch_on() else None
    try:
        return _link_metadata(url, folder)
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)


def _link_to_watch(chat_id, message, link):
    """A video link worth looking at before answering someone who talks to the persona: one in their
    message that this bot does not download itself (one it downloads is looked at in the downloaded
    file, see _asked_about_download), or one in the message they reply to."""
    if not _link_watch_on():
        return None
    from HELPERS import chat_settings
    from HELPERS.group_helpers import links_enabled
    if link and (chat_settings.site_skipped(chat_id, link.group(0)) or not links_enabled(chat_id)):
        return link.group(0)
    replied = getattr(message, "reply_to_message", None)
    if replied is not None and not getattr(getattr(replied, "from_user", None), "is_self", False):
        found = _URL_RE.search(getattr(replied, "text", None) or getattr(replied, "caption", None) or "")
        if found:
            _take_quiet(chat_id, replied.id)  # answered now, no second look when more replies come
            return found.group(0)
    return None


def _watch_and_respond(app, message, task, url):
    with typing(app, message.chat.id, getattr(message, "message_thread_id", None)):
        meta = _watch(url)
    if meta.get("frames") or meta.get("speech"):
        _note_watched(message.chat.id, message.id, meta)
    if meta:
        task += P.LINK_WATCHED.format(meta=json.dumps(meta, ensure_ascii=False)[:2500])
    _respond(app, message, task, True, False, True, True)


def _note_watched(chat_id, message_id, meta):
    """Keep in the history what the linked video shows, so later talk about it ("look what I sent")
    knows the persona has seen it."""
    seen = " / ".join(str(meta.get(k))[:220] for k in ("title", "frames", "speech") if meta.get(k))
    if not seen:
        return
    note = P.WATCHED_NOTE.format(seen=seen)
    with _lock:
        for item in reversed(_hist(chat_id)):
            if item.get("id") == message_id:
                if note not in item["text"]:
                    item["text"] = (item["text"][:180] + " " + note)[:500]
                break
        else:
            return
        items = list(_hist(chat_id))
    ai_memory.save_history(chat_id, items)


def _link_comment_job(app, message, url):
    chat_id = message.chat.id
    if not ai_client.budget_ok():  # nobody asked: not worth a download and the tokens when the budget is low
        logger.info(f"[AI] {chat_id} skipped a link comment: token budget")
        return
    meta = _watch(url)
    site = re.sub(r"^www\.", "", (re.findall(r"https?://([^/\s]+)", url) or [""])[0])
    seen = bool(meta.get("frames") or meta.get("speech"))
    task = (P.LINK_SEEN if seen else P.LINK_COMMENT).format(
        author=_author(message), site=site, meta=json.dumps(meta, ensure_ascii=False)[:2500] if meta else P.LINK_NO_META)
    if seen:
        _note_watched(chat_id, message.id, meta)
    # a video it really watched gets a word (thinking first) or at least a reaction
    if _respond(app, message, task, True, must=seen, budget_free=False):
        _link_misses.pop(chat_id, None)
    else:
        _link_misses[chat_id] = _link_misses.get(chat_id, 0) + 1
        logger.info(f"[AI] {chat_id} had nothing to say about the link, more likely next time")


def comment_link(app, message, url):
    """A link from a site the chat does not download: now and then the persona comments on it anyway."""
    from HELPERS.group_helpers import paused_until
    chat_id = message.chat.id
    if not _chat_on(chat_id) or not _allowed_chat(chat_id) or paused_until(chat_id) is not None:
        return
    text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    if _is_addressed(app, message, text):
        return  # the persona answers it anyway (observe_group_message)
    base = float(_tune(chat_id, "comment", _cfg("AI_COMMENT_PROBABILITY", 0.3)) or 0)
    # every link left without a word raises the chance for the next one (0.3, 0.6, 0.9, then surely)
    probability = min(1.0, base * (1 + _link_misses.get(chat_id, 0))) if base > 0 else 0
    if random.random() < probability and _can_reply(chat_id, spontaneous=True):
        _watch_executor.submit(_link_comment_job, app, message, url)
    else:
        _link_misses[chat_id] = _link_misses.get(chat_id, 0) + 1
        logger.info(f"[AI] {chat_id} skipped link not commented (chance {probability:.0%})")
        # not this time, unless the video is a hit or the chat starts answering it (see _hype_*)
        with _lock:
            _quiet_links[(chat_id, message.id)] = {"url": url, "at": time.time(), "by": set(), "msg": message}
            while len(_quiet_links) > 100:
                _quiet_links.pop(next(iter(_quiet_links)))
        _watch_executor.submit(_hype_check, app, message, url)


_quiet_links = {}  # (chat id, message id) -> a skipped link the persona kept quiet about


def _is_hit(meta) -> bool:
    """Lots of views, likes or comments: worth a look even if the dice said no."""
    limits = (("view_count", "AI_HYPE_VIEWS", 1_000_000), ("like_count", "AI_HYPE_LIKES", 100_000),
              ("comment_count", "AI_HYPE_COMMENTS", 2_000))
    for field, name, default in limits:
        limit = int(_cfg(name, default) or 0)
        if limit > 0 and int(meta.get(field) or 0) >= limit:
            return True
    return False


def _take_quiet(chat_id, message_id):
    with _lock:
        return _quiet_links.pop((chat_id, message_id), None)


def _hype_check(app, message, url):
    meta = _link_metadata(url)  # names and numbers only, no download; cached for the comment
    if meta and _is_hit(meta) and _can_reply(message.chat.id, spontaneous=True):
        if _take_quiet(message.chat.id, message.id):
            logger.info(f"[AI] {message.chat.id} {url[:80]} is a hit "
                        f"({meta.get('view_count')} views, {meta.get('like_count')} likes), looking anyway")
            _link_comment_job(app, message, url)


def observe_reaction(chat_id, message_id, actor=None, added=True, total=None):
    """A reaction on a message (from the raw update): reactions on a link the persona kept quiet about
    show the chat likes it, so it looks at the video after all (AI_HYPE_REACTIONS of them)."""
    need = int(_cfg("AI_HYPE_REACTIONS", 2) or 0)
    with _lock:
        item = _quiet_links.get((chat_id, message_id))
        if not item or need <= 0 or time.time() - item["at"] > 3600:
            return
        fans = item.setdefault("fans", set())
        if actor is not None:
            (fans.add if added else fans.discard)(actor)
        count = max(len(fans), int(total or 0))
        if count < need:
            return
    app = _app_ref
    if app is not None and _take_quiet(chat_id, message_id) and _can_reply(chat_id, spontaneous=False):
        logger.info(f"[AI] {chat_id} {count} reactions on {item['url'][:80]}, looking at it")
        _watch_executor.submit(_link_comment_job, app, item["msg"], item["url"])


def _hype_reply(app, message):
    """People answer a link the persona kept quiet about: the chat cares, so look at it after all."""
    replied = getattr(message, "reply_to_message", None)
    if replied is None:
        return
    chat_id = message.chat.id
    need = int(_cfg("AI_HYPE_REPLIES", 2) or 0)
    user = getattr(message, "from_user", None)
    who = getattr(user, "id", None)
    if who is None or getattr(user, "is_bot", False):
        return  # only people count, each of them once
    with _lock:
        item = _quiet_links.get((chat_id, replied.id))
        if not item or need <= 0 or time.time() - item["at"] > 3600:
            return
        item["by"].add(who)
        if len(item["by"]) < need:
            return
    if _take_quiet(chat_id, replied.id) and _can_reply(chat_id, spontaneous=False):
        logger.info(f"[AI] {chat_id} the chat is answering {item['url'][:80]}, looking at it")
        _watch_executor.submit(_link_comment_job, app, replied, item["url"])
