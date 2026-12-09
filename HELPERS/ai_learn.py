"""
What the AI buddy learns by watching a group chat, plus two small choices it makes on its own.

1. Phrasing habits of the chat. Every AI_LEARN_EVERY new human messages (and only when the token
   budget has room) one model call reads those messages and returns how people here phrase things
   in given situations: [{situation, style}]. They are merged into the "ai_expressions" collection
   {chat, situation, style, count, last}; a habit seen again gets count + 1. expressions_hint()
   samples a few of them, weighted by count, for the reply prompt: no extra model call.

2. Impressions of people. The same model call also rewrites a short profile of each person who
   spoke: how they talk, their humour, topics they like, how they treat the persona, what annoys
   them, how best to talk with them. It is about communication style only, never personal data
   (addresses, phones, passwords, money, health, work places, family). Profiles live per chat in
   "ai_profiles" {chat, uid, name, profile, at}, are learned only in groups and are only ever shown
   in the chat they were learned in.

3. pick_sticker(): fuzzy match of a wish ("facepalm", "😂") against the stickers the chat sent,
   then a random choice among the close matches where a recently sent sticker weighs less, so the
   same one is not repeated.

4. should_glance(): the chance that an ordinary message makes the persona look at the chat. The
   chattiness setting is a "talk value" whose square is the probability, so low settings stay
   really quiet and attention raises the chance smoothly.

Without MongoDB everything is kept in RAM until a restart.
"""

import difflib
import heapq
import json
import math
import random
import re
import threading
import time

from CONFIG.config import Config
from HELPERS import ai_client
from HELPERS import ai_prompts as P
from HELPERS.logger import logger

_EXPRESSIONS = "ai_expressions"
_PROFILES = "ai_profiles"
_STATE = "ai_learn_state"

_PROFILE_MAX = 300
_FIELD_MAX = 60
_MIN_STYLES = 4            # fewer learned habits than this are too noisy to show
_BATCH_MAX = 60            # messages given to one learning call
_STYLES_PER_CALL = 10

_lock = threading.RLock()
_styles = {}               # chat -> list of {"_id", "situation", "style", "count", "last"}
_profiles = {}             # chat -> {uid: {"name", "profile", "at"}}; chat GENERAL = the person anywhere
GENERAL = 0
_marks = {}                # chat -> (at, id) of the last message already learned from
_running = set()

_PRIVATE_RE = re.compile(
    r"(\+?\d[\d\s\-().]{7,}\d)|([\w.+-]+@[\w-]+\.[\w.]+)|(https?://|www\.)|(\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b)", re.I)
_MEDIA_RE = re.compile(r"\[(photo|sticker|gif|video|voice|meme|circle)", re.I)


def _cfg(name, default):
    value = getattr(Config, name, None)
    return default if value in (None, "") else value


def _on(name, default="on") -> bool:
    return str(_cfg(name, default)).strip().lower() not in ("off", "0", "no", "false", "none")


def _collection(name):
    from HELPERS import state_store
    if not state_store.enabled():
        return None
    try:
        return state_store._db()[name]
    except Exception as e:
        logger.warning(f"[LEARN] MongoDB unavailable: {e}")
        return None


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

def _load_styles(chat_id) -> list:
    chat_id = int(chat_id)
    with _lock:
        if chat_id in _styles:
            return _styles[chat_id]
    rows = []
    coll = _collection(_EXPRESSIONS)
    if coll is not None:
        try:
            rows = [{"_id": d.get("_id"), "situation": d.get("situation", ""), "style": d.get("style", ""),
                     "count": int(d.get("count", 1) or 1), "last": float(d.get("last", 0) or 0)}
                    for d in coll.find({"chat": chat_id})]
        except Exception as e:
            logger.warning(f"[LEARN] load expressions {chat_id} failed: {e}")
    with _lock:
        return _styles.setdefault(chat_id, rows)


def _load_profiles(chat_id) -> dict:
    chat_id = int(chat_id)
    with _lock:
        if chat_id in _profiles:
            return _profiles[chat_id]
    found = {}
    coll = _collection(_PROFILES)
    if coll is not None:
        try:
            for d in coll.find({"chat": chat_id}):
                found[int(d["uid"])] = {"name": d.get("name", ""), "profile": d.get("profile", ""),
                                        "at": float(d.get("at", 0) or 0)}
        except Exception as e:
            logger.warning(f"[LEARN] load profiles {chat_id} failed: {e}")
    with _lock:
        return _profiles.setdefault(chat_id, found)


def _load_mark(chat_id):
    chat_id = int(chat_id)
    with _lock:
        if chat_id in _marks:
            return _marks[chat_id]
    mark = None
    coll = _collection(_STATE)
    if coll is not None:
        try:
            doc = coll.find_one({"_id": chat_id})
            if doc:
                mark = (int(doc.get("at", 0) or 0), doc.get("id"))
        except Exception as e:
            logger.warning(f"[LEARN] load state {chat_id} failed: {e}")
    with _lock:
        return _marks.setdefault(chat_id, mark)


def _save_mark(chat_id, mark):
    with _lock:
        _marks[int(chat_id)] = mark
    coll = _collection(_STATE)
    if coll is not None and mark:
        try:
            coll.update_one({"_id": int(chat_id)}, {"$set": {"at": mark[0], "id": mark[1]}}, upsert=True)
        except Exception as e:
            logger.warning(f"[LEARN] save state {chat_id} failed: {e}")


def _norm_style(style) -> str:
    style = re.sub(r"\s+", " ", str(style or "")).strip().strip("\"'«»“”").strip()
    style = re.sub(r"^(use|uses|say|says|using|you can)\s+", "", style, flags=re.I).strip().strip("\"'«»“”").strip()
    return style[:_FIELD_MAX]


def _store_styles(chat_id, pairs):
    """Merge (situation, style) pairs: the same style again counts up, otherwise a new habit."""
    chat_id = int(chat_id)
    rows = _load_styles(chat_id)
    coll = _collection(_EXPRESSIONS)
    now = time.time()
    written = 0
    with _lock:
        for situation, style in pairs:
            key = style.casefold()
            row = next((r for r in rows if r["style"].casefold() == key), None)
            if row is not None:
                row["count"] += 1
                row["last"] = now
                row["situation"] = situation
            else:
                row = {"_id": None, "situation": situation, "style": style, "count": 1, "last": now}
                rows.append(row)
            if coll is not None:
                try:
                    if row["_id"] is None:
                        row["_id"] = coll.insert_one({"chat": chat_id, "situation": situation, "style": style,
                                                      "count": 1, "last": now}).inserted_id
                    else:
                        coll.update_one({"_id": row["_id"]},
                                        {"$set": {"situation": situation, "last": now, "count": row["count"]}})
                except Exception as e:
                    logger.warning(f"[LEARN] save expression failed: {e}")
            written += 1
        limit = int(_cfg("AI_LEARN_MAX_STYLES", 60) or 60)
        if len(rows) > limit:
            rows.sort(key=lambda r: (r["count"], r["last"]), reverse=True)
            dropped = rows[limit:]
            del rows[limit:]
            ids = [r["_id"] for r in dropped if r["_id"] is not None]
            if coll is not None and ids:
                try:
                    coll.delete_many({"_id": {"$in": ids}})
                except Exception as e:
                    logger.warning(f"[LEARN] trim expressions failed: {e}")
    return written


def _store_profile(chat_id, uid, name, profile):
    chat_id, uid = int(chat_id), int(uid)
    profiles = _load_profiles(chat_id)
    now = time.time()
    with _lock:
        profiles[uid] = {"name": name, "profile": profile, "at": now}
    coll = _collection(_PROFILES)
    if coll is not None:
        try:
            coll.update_one({"_id": f"{chat_id}:{uid}"},
                            {"$set": {"chat": chat_id, "uid": uid, "name": name, "profile": profile, "at": now}},
                            upsert=True)
        except Exception as e:
            logger.warning(f"[LEARN] save profile failed: {e}")


_TRASH = "ai_profiles_trash"
_TRASH_DAYS = 30


def forget_profile(chat_id, uid, everywhere=True) -> bool:
    """
    Drop what the persona thinks of one person: in this chat, and (everywhere=True) the general picture too.
    Kept in a trash for _TRASH_DAYS so restore_profile() can bring it back. True if there was something.
    """
    uid, removed = int(uid), {}
    for chat in ([int(chat_id), GENERAL] if everywhere else [int(chat_id)]):
        profiles = _load_profiles(chat)
        with _lock:
            old = profiles.pop(uid, None)
        if old:
            removed[str(chat)] = old
        coll = _collection(_PROFILES)
        if coll is not None:
            try:
                coll.delete_one({"_id": f"{chat}:{uid}"})
            except Exception as e:
                logger.warning(f"[LEARN] forget profile failed: {e}")
    trash = _collection(_TRASH)
    if removed and trash is not None:
        try:
            trash.replace_one({"_id": uid}, {"_id": uid, "at": time.time(), "profiles": removed}, upsert=True)
        except Exception as e:
            logger.warning(f"[LEARN] profile trash failed: {e}")
    elif removed:
        with _lock:
            _trash_ram[uid] = {"at": time.time(), "profiles": removed}
    return bool(removed)


_trash_ram = {}


def restore_profile(uid) -> bool:
    """Bring back what forget_profile() removed (within _TRASH_DAYS)."""
    uid = int(uid)
    trash = _collection(_TRASH)
    doc = None
    if trash is not None:
        try:
            doc = trash.find_one({"_id": uid})
        except Exception as e:
            logger.warning(f"[LEARN] profile trash read failed: {e}")
    with _lock:
        doc = doc or _trash_ram.pop(uid, None)
    if not doc or time.time() - float(doc.get("at", 0)) > _TRASH_DAYS * 86400:
        return False
    for chat, old in (doc.get("profiles") or {}).items():
        _store_profile(int(chat), uid, old.get("name", ""), old.get("profile", ""))
    if trash is not None:
        try:
            trash.delete_one({"_id": uid})
        except Exception:
            pass
    return True


def forget_chat(chat_id):
    """Drop all phrasing habits and profiles of a chat."""
    chat_id = int(chat_id)
    with _lock:
        _styles.pop(chat_id, None)
        _profiles.pop(chat_id, None)
        _marks.pop(chat_id, None)
    for name, query in ((_EXPRESSIONS, {"chat": chat_id}), (_PROFILES, {"chat": chat_id}), (_STATE, {"_id": chat_id})):
        coll = _collection(name)
        if coll is not None:
            try:
                coll.delete_many(query)
            except Exception as e:
                logger.warning(f"[LEARN] forget {name} failed: {e}")


# ---------------------------------------------------------------------------
# Learning: one model call for phrasing habits and profiles
# ---------------------------------------------------------------------------

def _new_items(chat_id, items):
    """Messages after the last one already learned from."""
    items = [i for i in (items or []) if isinstance(i, dict) and (i.get("text") or "").strip()]
    mark = _load_mark(chat_id)
    if not mark:
        return items
    at, mid = mark
    for index in range(len(items) - 1, -1, -1):
        if int(items[index].get("at") or 0) == at and items[index].get("id") == mid:
            return items[index + 1:]
    return [i for i in items if int(i.get("at") or 0) > at]


def maybe_learn(chat_id, items, background=True) -> bool:
    """
    Call after a group message was remembered (items = the chat's history list). Every
    AI_LEARN_EVERY new human messages, when the token budget has room, one model call learns the
    chat's phrasing habits and (AI_LEARN_PROFILES) updates the profiles of the people who spoke.
    Runs in a background thread unless background=False. Returns True when learning started.
    """
    try:
        chat_id = int(chat_id)
    except (TypeError, ValueError):
        return False
    every = int(_cfg("AI_LEARN_EVERY", 25) or 0)
    if every <= 0 or chat_id >= 0:
        return False
    new = _new_items(chat_id, items)
    if sum(1 for i in new if not i.get("own")) < every or not ai_client.budget_ok(0.5):
        return False
    with _lock:
        if chat_id in _running:
            return False
        _running.add(chat_id)
    batch = new[-_BATCH_MAX:]
    if background:
        threading.Thread(target=_learn_job, args=(chat_id, batch), daemon=True).start()
    else:
        _learn_job(chat_id, batch)
    return True


def maybe_update_profiles(chat_id, items, background=True) -> bool:
    """Profiles are updated by the same call as the phrasing habits: same cadence, same budget."""
    return maybe_learn(chat_id, items, background)


def _learn_job(chat_id, batch):
    try:
        result = learn(chat_id, batch)
        last = batch[-1]
        _save_mark(chat_id, (int(last.get("at") or 0), last.get("id")))
        logger.info(f"[LEARN] {chat_id}: {result['styles']} phrasing habit(s), {result['profiles']} profile(s) "
                    f"from {len(batch)} messages")
    except Exception as e:
        logger.warning(f"[LEARN] {chat_id} failed: {e}")
    finally:
        with _lock:
            _running.discard(chat_id)


def build_learn_prompt(chat_id, batch):
    """(prompt, lines, people): the learning task and the maps from line numbers / P-labels back."""
    with_profiles = _on("AI_LEARN_PROFILES") and int(chat_id) < 0
    people, labels = {}, {}
    rows = []
    for number, item in enumerate(batch, 1):
        author = re.sub(r"\s+", " ", str(item.get("author") or "?")).strip()[:40]
        text = re.sub(r"\s+", " ", str(item.get("raw") or item.get("text") or "")).strip()[:300]
        if item.get("own"):
            rows.append(f"[{number}] {P.YOU} {author}: {text}")
            continue
        uid = item.get("uid")
        label = ""
        if uid is not None:
            try:
                uid = int(uid)
            except (TypeError, ValueError):
                uid = None
        if uid is not None:
            if uid not in labels:
                labels[uid] = f"P{len(labels) + 1}"
                people[labels[uid]] = (uid, author)
            label = labels[uid] + " "
        rows.append(f"[{number}] {label}{author}: {text}")
    known = ""
    if with_profiles and people:
        here, general = _load_profiles(chat_id), _load_profiles(GENERAL)

        def _known(uid):
            return (f"general: {general.get(uid, {}).get('profile') or P.LEARN_NO_PROFILE} | "
                    f"here: {here.get(uid, {}).get('profile') or P.LEARN_NO_PROFILE}")
        known = "\n".join(f"{label} {name}: {_known(uid)}" for label, (uid, name) in people.items())
    prompt = P.LEARN.format(lines="\n".join(rows), styles_max=_STYLES_PER_CALL, profile_max=_PROFILE_MAX,
                            profiles=P.LEARN_PROFILES_PART.format(known=known, profile_max=_PROFILE_MAX)
                            if known else P.LEARN_NO_PROFILES)
    return prompt, batch, people


def parse_json(raw):
    """The first JSON object (or array) in a model answer, tolerating code fences and trailing commas."""
    text = re.sub(r"```(?:json)?", "", str(raw or ""), flags=re.I).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = text.find(opener), text.rfind(closer)
        if start < 0 or end <= start:
            continue
        chunk = text[start:end + 1]
        for candidate in (chunk, re.sub(r",\s*([}\]])", r"\1", chunk)):
            try:
                return json.loads(candidate)
            except ValueError:
                continue
    return None


def _persona_names():
    names = [str(_cfg("AI_PERSONA_NAME", "") or "")]
    return {n.strip().casefold() for n in names if n.strip()}


def _filter_styles(raw_styles, batch):
    """Keep habits taken from a human line, without media markers, names of the persona or prompt examples."""
    banned = _persona_names()
    examples = {_norm_style(s).casefold() for s in P.LEARN_EXAMPLE_STYLES}
    out, seen = [], set()
    for entry in raw_styles if isinstance(raw_styles, list) else []:
        if not isinstance(entry, dict):
            continue
        situation = re.sub(r"\s+", " ", str(entry.get("situation") or "")).strip()[:_FIELD_MAX]
        style = _norm_style(entry.get("style"))
        number = int(re.sub(r"\D", "", str(entry.get("id", "")))[:6] or 0)
        if not 1 <= number <= len(batch) or batch[number - 1].get("own"):
            continue
        if not situation or not style or style.casefold() in seen or style.casefold() in examples:
            continue
        lowered = f"{situation} {style}".casefold()
        if any(name in lowered for name in banned) or _MEDIA_RE.search(lowered) or _PRIVATE_RE.search(style):
            continue
        seen.add(style.casefold())
        out.append((situation, style))
    return out[:_STYLES_PER_CALL]


def _clean_profile(text) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if not text or text in ("-", "—") or _PRIVATE_RE.search(text):
        return ""
    if len(text) > _PROFILE_MAX:
        cut = text[:_PROFILE_MAX]
        text = cut[:cut.rfind(" ")] if " " in cut[100:] else cut
    return text.rstrip(" ,;")


def learn(chat_id, batch) -> dict:
    """One model call over `batch`; stores what came back. Returns {"styles": n, "profiles": n}."""
    prompt, batch, people = build_learn_prompt(chat_id, batch)
    raw = ai_client.complete(P.LEARN_SYSTEM, [{"role": "user", "content": prompt}], max_tokens=700)
    data = parse_json(raw)
    if isinstance(data, list):
        data = {"styles": data}
    if not isinstance(data, dict):
        logger.info(f"[LEARN] {chat_id}: answer was not JSON")
        return {"styles": 0, "profiles": 0}
    styles = _filter_styles(data.get("styles"), batch)
    written = _store_styles(chat_id, styles) if styles else 0
    updated = 0
    if people and _on("AI_LEARN_PROFILES") and int(chat_id) < 0:
        for entry in data.get("people") or []:
            if not isinstance(entry, dict):
                continue
            label = str(entry.get("who") or "").strip().upper().split(" ")[0]
            if label not in people:
                continue
            uid, name = people[label]

            def _text(key):
                return _clean_profile(re.sub(r"\bP\d+\b",
                                             lambda m: people[m.group(0)][1] if m.group(0) in people else m.group(0),
                                             str(entry.get(key) or "")))
            general, here = _text("general") or _text("profile"), _text("here")
            if general:
                _store_profile(GENERAL, uid, name, general)  # the same person in every chat
            if here:
                _store_profile(chat_id, uid, name, here)     # how they are in this group
            updated += bool(general or here)
    return {"styles": written, "profiles": updated}


# ---------------------------------------------------------------------------
# Prompt fragments (no model call)
# ---------------------------------------------------------------------------

def _weights(rows):
    """Count mapped linearly onto 1..5: frequent habits are up to five times likelier."""
    counts = [max(0.0, float(r.get("count", 1) or 1)) for r in rows]
    low, high = min(counts), max(counts)
    if high == low:
        return [1.0] * len(rows)
    return [1.0 + 4.0 * (c - low) / (high - low) for c in counts]


def weighted_sample(rows, k):
    """k distinct rows, likelier by count (weighted sampling without replacement)."""
    if k <= 0 or not rows:
        return []
    if len(rows) <= k:
        return list(rows)
    keyed = [(random.random() ** (1.0 / w), n) for n, w in enumerate(_weights(rows))]
    return [rows[n] for _, n in heapq.nlargest(k, keyed)]


def expressions_hint(chat_id, k=3) -> str:
    """A few of the chat's phrasing habits for the reply prompt, '' if too few are known."""
    try:
        if int(chat_id) >= 0:
            return ""
        with _lock:
            rows = list(_load_styles(chat_id))
    except Exception:
        return ""
    if len(rows) < _MIN_STYLES:
        return ""
    picked = weighted_sample(rows, k)
    lines = "\n".join(P.LEARN_STYLE_LINE.format(situation=r["situation"], style=r["style"]) for r in picked)
    return P.LEARN_STYLES_HINT.format(lines=lines) if lines else ""


def profiles_hint(chat_id, uids) -> str:
    """
    Impressions of the given people (e.g. who is in the transcript): who they are in general plus how they
    are in this group; in a private chat only the general part ('' if nothing is known).
    """
    try:
        general = _load_profiles(GENERAL)
        local = _load_profiles(chat_id) if int(chat_id) < 0 else {}
    except Exception:
        return ""
    lines, seen = [], set()
    for uid in uids or []:
        try:
            uid = int(uid)
        except (TypeError, ValueError):
            continue
        if uid in seen:
            continue
        seen.add(uid)
        with _lock:
            whole, here = general.get(uid) or {}, local.get(uid) or {}
        text = whole.get("profile") or ""
        if here.get("profile"):
            text = P.LEARN_PROFILE_HERE.format(general=text, here=here["profile"]) if text else here["profile"]
        if text:
            lines.append(P.LEARN_PROFILE_LINE.format(name=here.get("name") or whole.get("name") or "?", profile=text))
        if len(lines) >= 4:
            break
    return P.LEARN_PROFILES_HINT.format(lines="\n".join(lines)) if lines else ""


def _name_re(name):
    stems = []
    for word in re.findall(r"\w{3,}", (name or "").lower()):
        stems.append(re.escape(word[:-2] if len(word) >= 6 else word))
    return re.compile(r"\b(" + "|".join(stems) + r")\w{0,4}\b", re.IGNORECASE) if stems else None


def profiles_about(text, groups, titles=None) -> str:
    """
    In a private chat: impressions of the people the text names, from every given group (general part plus
    how they are in each group). '' if nobody known is named.
    """
    if not text:
        return ""
    titles = titles or {}
    try:
        general = _load_profiles(GENERAL)
        local = {int(g): _load_profiles(g) for g in groups or []}
    except Exception:
        return ""
    with _lock:
        names = {}
        for uid, row in general.items():
            names[uid] = row.get("name") or ""
        for rows in local.values():
            for uid, row in rows.items():
                names.setdefault(uid, row.get("name") or "")
    lines = []
    for uid, name in names.items():
        pattern = _name_re(name)
        if not pattern or not pattern.search(text):
            continue
        with _lock:
            parts = [(general.get(uid) or {}).get("profile") or ""]
            for group, rows in local.items():
                here = (rows.get(uid) or {}).get("profile")
                if here:
                    parts.append(f"in «{titles.get(group) or group}»: {here}")
        text_parts = "; ".join(p for p in parts if p)
        if text_parts:
            lines.append(P.LEARN_PROFILE_LINE.format(name=name or "?", profile=text_parts))
        if len(lines) >= 4:
            break
    return P.PROFILES_ABOUT.format(lines="\n".join(lines)) if lines else ""


# ---------------------------------------------------------------------------
# Stickers
# ---------------------------------------------------------------------------

_MIN_SIMILARITY = 0.5      # below this a sticker does not match the wish at all
_SCORE_WINDOW = 0.1        # candidates this close to the best one take part in the draw
_EXPANSION_WINDOW = 0.18   # wider window when the best one was just sent and is alone
_EXPANSION_MIN = 0.3
_TEMPERATURE = 0.05        # how sharply a better score wins the draw
_RECENT_WEIGHT = 0.2       # weight of a sticker that was just sent (recovers over the window)
_CANDIDATES = 10


def _tags(description):
    return [t.strip() for t in re.split(r"[,:;/|()\n]+|\s[-–—]\s", description or "") if t.strip()]


def _word_overlap(want_words, text):
    """Share of the wished words found in the text (a 4-letter stem is enough for inflected languages)."""
    if not want_words:
        return 0.0
    words = re.findall(r"\w+", text.lower())
    hits = sum(1 for w in want_words if any(x == w or (len(w) >= 4 and x[:4] == w[:4]) for x in words))
    return hits / len(want_words)


def _sticker_score(want, emoji, description):
    want_l = want.lower()
    if emoji and (emoji in want or (want.strip() and want.strip() in emoji)):
        return 1.0
    pieces = _tags(description) + ([description] if description else [])
    ratio = max((difflib.SequenceMatcher(None, want_l, p.lower()).ratio() for p in pieces), default=0.0)
    return max(ratio, _word_overlap(re.findall(r"\w{3,}", want_l), description or ""))


def pick_sticker(candidates, want, recent, window=None):
    """
    file_id of the sticker that best fits `want` (an emoji or a few words), None if nothing fits.
    candidates: [(file_id, emoji, description)]; recent: file_ids sent lately, oldest first.
    Among the close matches the choice is random; a sticker sent within the last `window` sends
    (AI_STICKER_COOLDOWN, default 4) weighs only 0.2..1 of a fresh one. With no wish: any sticker,
    the same cooldown applies.
    """
    pool = [(c[0], (c[1] if len(c) > 1 else "") or "", (c[2] if len(c) > 2 else "") or "") for c in candidates or []
            if c and c[0]]
    if not pool:
        return None
    want = (want or "").strip()
    if want:
        scores = {}
        for fid, emoji, desc in pool:
            score = _sticker_score(want, emoji, desc)
            if score >= _MIN_SIMILARITY:
                scores[fid] = max(score, scores.get(fid, 0.0))
        if not scores:
            return None
    else:
        scores = {fid: 1.0 for fid, _, _ in pool}
    recent = [r for r in (recent or []) if r]
    window = max(1, int(window or _cfg("AI_STICKER_COOLDOWN", 4) or 4))
    ranked = sorted(scores, key=scores.__getitem__, reverse=True)[:_CANDIDATES if want else len(scores)]
    best = scores[ranked[0]]
    chosen = [f for f in ranked if best - scores[f] <= _SCORE_WINDOW]
    if len(chosen) == 1 and chosen[0] in recent:
        chosen += [f for f in ranked if f not in chosen and best - scores[f] <= _EXPANSION_WINDOW
                   and scores[f] > _EXPANSION_MIN]
    since = {fid: len(recent) - n - 1 for n, fid in enumerate(recent)}  # later sends overwrite earlier
    weights = []
    for fid in chosen:
        recovery = min(1.0, since.get(fid, window) / window)
        weights.append(math.exp((scores[fid] - best) / _TEMPERATURE) * (_RECENT_WEIGHT + (1 - _RECENT_WEIGHT) * recovery))
    return random.choices(chosen, weights=weights, k=1)[0]


# ---------------------------------------------------------------------------
# When to glance at the chat
# ---------------------------------------------------------------------------

def glance_chance(base, attention, unread) -> float:
    """
    Probability for should_glance(). base (AI_REACT_PROBABILITY) is the chance in a calm chat; its
    square root is the talk value. Attention (0..1) up to doubles it and a pile of unread messages
    up to ~1.7x; the result is squared back, so a quiet setting stays quiet while an attentive
    persona in a busy chat looks almost every time. Capped at 0.9.
    """
    base = max(0.0, min(1.0, float(base or 0)))
    if base <= 0:
        return 0.0
    talk = math.sqrt(base) * (1 + max(0.0, min(1.0, float(attention or 0))))
    talk *= math.sqrt(min(3.0, 1 + max(0, int(unread or 0)) / 5))
    return min(0.9, min(1.0, talk) ** 2)


def should_glance(base, attention, unread, mentioned) -> bool:
    """Whether this message makes the persona look at the chat later. A mention always does."""
    if mentioned:
        return True
    return random.random() < glance_chance(base, attention, unread)


def expected_gap(times):
    """Mean seconds between the given message times (None for fewer than two): a natural glance delay."""
    times = sorted(set(float(t) for t in times or []))
    if len(times) < 2:
        return None
    return (times[-1] - times[0]) / (len(times) - 1)
