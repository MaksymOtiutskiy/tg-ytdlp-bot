"""
The AI buddy's character ("persona") as one shared document the owners edit, and the bot
appends to when its character changes.

Sources, first that works:
0. The text the owner sent in the /setup wizard (AI_PERSONA_TEXT, kept by HELPERS/bot_settings.py).
1. Google Docs via a service account: AI_PERSONA_DOC (document URL or id) + the service account key
   in GOOGLE_SERVICE_ACCOUNT_JSON (JSON text) or a file (GOOGLE_SERVICE_ACCOUNT_FILE, or the Render
   secret file /etc/secrets/google_service_account.json). Read and write: new traits are appended to
   the document itself. Share the document with the service account e-mail as Editor.
2. Google Docs shared "anyone with the link can view" (AI_PERSONA_DOC, no service account): read only;
   new traits are kept in MongoDB (DATABASE_URL) and added to the prompt.
3. A file: AI_PERSONA_FILE, /etc/secrets/ai_persona.txt or the git-ignored CONFIG/ai_persona.txt
   (traits go to MongoDB, or a local file when there is no database).

The text is cached for AI_PERSONA_REFRESH seconds (default 300), so edits in the document reach the
bot without a restart.
"""

import functools
import json
import os
import re
import threading
import time

from CONFIG.config import Config
from HELPERS.logger import logger

# heading above the traits the bot adds; AI_TRAITS_HEADING keeps an existing document's own heading
TRAITS_HEADING = os.environ.get("AI_TRAITS_HEADING") or getattr(Config, "AI_TRAITS_HEADING", None) or \
    "How I change (I add these myself):"
_DOC_SCOPE = "https://www.googleapis.com/auth/documents"
_FILE_CANDIDATES = ("/etc/secrets/ai_persona.txt", "CONFIG/ai_persona.txt")
_SA_FILE_CANDIDATES = ("/etc/secrets/google_service_account.json", "CONFIG/google_service_account.json")
_lock = threading.RLock()
_cache = {"text": None, "at": 0.0, "source": None}
_local_traits_file = os.path.join("users", "ai_persona_traits.json")


def _cfg(name, default=None):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return value if value not in (None, "") else default


def _doc_id():
    value = _cfg("AI_PERSONA_DOC")
    if not value:
        return None
    match = re.search(r"/document/d/([A-Za-z0-9_-]+)", value)
    return match.group(1) if match else value.strip()


# ---------------------------------------------------------------------------
# Google Docs
# ---------------------------------------------------------------------------

def _service_account_info():
    raw = _cfg("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw:
        try:
            return json.loads(raw)
        except ValueError:
            logger.error("[PERSONA] GOOGLE_SERVICE_ACCOUNT_JSON is not valid JSON")
            return None
    for path in filter(None, (_cfg("GOOGLE_SERVICE_ACCOUNT_FILE"),) + _SA_FILE_CANDIDATES):
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError) as e:
                logger.error(f"[PERSONA] Cannot read service account file {path}: {e}")
    return None


@functools.lru_cache(maxsize=1)
def _session():
    info = _service_account_info()
    if not info:
        return None
    from HELPERS.lazy_pip import need
    if not need("google.auth"):
        logger.warning("[PERSONA] google-auth is missing: pip install google-auth (service account access)")
        return None
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    creds = service_account.Credentials.from_service_account_info(info, scopes=[_DOC_SCOPE])
    return AuthorizedSession(creds)


def _doc_text_from_api(doc_id):
    response = _session().get(f"https://docs.googleapis.com/v1/documents/{doc_id}", timeout=30)
    response.raise_for_status()
    parts = []
    for element in response.json().get("body", {}).get("content", []):
        for run in (element.get("paragraph") or {}).get("elements", []):
            parts.append((run.get("textRun") or {}).get("content", ""))
    return "".join(parts)


def _doc_text_public(doc_id):
    import requests
    response = requests.get(f"https://docs.google.com/document/d/{doc_id}/export?format=txt", timeout=30)
    response.raise_for_status()
    return response.content.decode("utf-8-sig", errors="replace")


def _doc_append(doc_id, text):
    body = {"requests": [{"insertText": {"endOfSegmentLocation": {"segmentId": ""}, "text": text}}]}
    response = _session().post(f"https://docs.googleapis.com/v1/documents/{doc_id}:batchUpdate",
                               json=body, timeout=30)
    response.raise_for_status()


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def _read_source():
    text = _cfg("AI_PERSONA_TEXT")  # written by the owner in the /setup wizard
    if text:
        return str(text), "setup"
    doc_id = _doc_id()
    if doc_id:
        try:
            if _session() is not None:
                return _doc_text_from_api(doc_id), "gdoc-rw"
            return _doc_text_public(doc_id), "gdoc-ro"
        except Exception as e:
            logger.warning(f"[PERSONA] Cannot read Google Doc: {e}")
    for path in filter(None, (_cfg("AI_PERSONA_FILE"),) + _FILE_CANDIDATES):
        try:
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    return f.read(), "file"
        except OSError as e:
            logger.warning(f"[PERSONA] Cannot read {path}: {e}")
    return "", None


def _stored_traits():
    from HELPERS import state_store
    if state_store.enabled():
        return list(state_store.kv_get("ai_persona_traits", []) or [])
    try:
        with open(_local_traits_file, encoding="utf-8") as f:
            return list(json.load(f))
    except (OSError, ValueError):
        return []


def get_text() -> str:
    """Current persona text (document + traits), refreshed every AI_PERSONA_REFRESH seconds."""
    ttl = float(_cfg("AI_PERSONA_REFRESH", 300) or 300)
    with _lock:
        if _cache["text"] is not None and time.time() - _cache["at"] < ttl:
            return _cache["text"]
    text, source = _read_source()
    text = (text or "").strip()
    if source != "gdoc-rw":
        traits = _stored_traits()
        if traits:
            text += "\n\n" + TRAITS_HEADING + "\n" + "\n".join(f"- {t}" for t in traits)
    with _lock:
        if text or _cache["text"] is None:
            _cache.update(text=text, at=time.time(), source=source)
            if source:
                logger.info(f"[PERSONA] loaded from {source} ({len(text)} chars)")
        return _cache["text"]


# ---------------------------------------------------------------------------
# Writing: the character grows
# ---------------------------------------------------------------------------

_day_counter = {"day": None, "count": 0}


def add_trait(trait: str) -> bool:
    """Append a new trait to the persona (the Google Doc itself when possible)."""
    trait = " ".join((trait or "").split())[:200]
    if len(trait) < 3:
        return False
    current = get_text() or ""
    if trait.lower() in current.lower():
        return False
    limit = int(_cfg("AI_TRAITS_PER_DAY", 5) or 5)
    today = time.strftime("%Y-%m-%d")
    with _lock:
        if _day_counter["day"] != today:
            _day_counter.update(day=today, count=0)
        if _day_counter["count"] >= limit:
            logger.info("[PERSONA] daily trait limit reached")
            return False
        _day_counter["count"] += 1

    doc_id = _doc_id()
    if doc_id and _session() is not None:
        try:
            prefix = "" if TRAITS_HEADING in current else "\n\n" + TRAITS_HEADING
            _doc_append(doc_id, f"{prefix}\n- {trait}")
            logger.info(f"[PERSONA] trait added to Google Doc: {trait}")
            _invalidate()
            return True
        except Exception as e:
            logger.warning(f"[PERSONA] Cannot write to Google Doc, keeping trait locally: {e}")

    traits = _stored_traits()
    traits.append(trait)
    traits = traits[-int(_cfg("AI_TRAITS_MAX", 50) or 50):]
    from HELPERS import state_store
    if state_store.enabled():
        state_store.kv_set("ai_persona_traits", traits)
    else:
        try:
            os.makedirs(os.path.dirname(_local_traits_file), exist_ok=True)
            with open(_local_traits_file, "w", encoding="utf-8") as f:
                json.dump(traits, f, ensure_ascii=False, indent=0)
        except OSError as e:
            logger.warning(f"[PERSONA] Cannot save trait: {e}")
            return False
    logger.info(f"[PERSONA] trait stored: {trait}")
    _invalidate()
    return True


def _invalidate():
    with _lock:
        _cache.update(text=None, at=0.0)
