"""
Media from the internet for the AI buddy.

- GIF search: GIPHY API (GIPHY_API_KEY). GIPHY_RATING: g | pg | pg-13 | r (default r).
- Memes with captions: Imgflip API (IMGFLIP_API_KEY); templates come from get_memes.
"""

import functools
import os
import random
import time

import requests

from CONFIG.config import Config
from HELPERS.logger import logger


def _cfg(name, default=None):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return value if value not in (None, "") else default


def giphy_enabled() -> bool:
    return bool(_cfg("GIPHY_API_KEY"))


def imgflip_enabled() -> bool:
    return bool(_cfg("IMGFLIP_API_KEY"))


def search_gif(query: str):
    """URL of an MP4 (preferred) or GIF for the query, picked at random from the top results."""
    if not giphy_enabled() or not query:
        return None
    params = {
        "api_key": _cfg("GIPHY_API_KEY"),
        "q": query[:50],
        "limit": 10,
        "rating": _cfg("GIPHY_RATING", "r"),
        "lang": _cfg("GIPHY_LANG", "uk"),
    }
    try:
        response = requests.get("https://api.giphy.com/v1/gifs/search", params=params, timeout=15)
        response.raise_for_status()
        results = response.json().get("data") or []
    except Exception as e:
        logger.warning(f"[MEDIA] GIPHY search failed: {e}")
        return None
    if not results:
        return None
    images = random.choice(results[:5]).get("images") or {}
    for rendition, field in (("fixed_height", "mp4"), ("downsized_small", "mp4"), ("original", "mp4"),
                             ("downsized", "url"), ("fixed_height", "url")):
        url = (images.get(rendition) or {}).get(field)
        if url:
            return url
    return None


_templates_cache = {"at": 0.0, "items": []}


def meme_templates():
    """[(id, name, box_count)] of popular Imgflip templates, cached for a day."""
    if time.time() - _templates_cache["at"] < 86400 and _templates_cache["items"]:
        return _templates_cache["items"]
    try:
        response = requests.get("https://api.imgflip.com/get_memes", timeout=15)
        response.raise_for_status()
        memes = (response.json().get("data") or {}).get("memes") or []
        items = [(str(m["id"]), m["name"], int(m.get("box_count") or 2)) for m in memes if m.get("id")]
        if items:
            _templates_cache.update(at=time.time(), items=items)
    except Exception as e:
        logger.warning(f"[MEDIA] Imgflip templates failed: {e}")
    return _templates_cache["items"]


def template_names(limit=40):
    return ", ".join(f"{name} ({boxes})" for _, name, boxes in meme_templates()[:limit])


def _find_template(name: str):
    name = (name or "").strip().lower()
    if not name:
        return None
    items = meme_templates()
    for item in items:
        if item[0] == name or item[1].lower() == name:
            return item
    for item in items:
        if name in item[1].lower() or item[1].lower() in name:
            return item
    return None


def make_meme(template: str, texts):
    """Caption an Imgflip template; returns the image URL or None."""
    if not imgflip_enabled():
        return None
    item = _find_template(template)
    if not item:
        logger.info(f"[MEDIA] Unknown meme template: {template}")
        return None
    data = {"template_id": item[0]}
    for i, text in enumerate([t.strip() for t in texts if t and t.strip()][:max(1, item[2])]):
        data[f"boxes[{i}][text]"] = text[:200]
    try:
        response = requests.post("https://api.imgflip.com/caption_image", data=data, timeout=20,
                                 headers={"Authorization": f"Bearer {_cfg('IMGFLIP_API_KEY')}"})
        response.raise_for_status()
        payload = response.json()
    except Exception as e:
        logger.warning(f"[MEDIA] Imgflip caption failed: {e}")
        return None
    if not payload.get("success"):
        logger.warning(f"[MEDIA] Imgflip error: {payload.get('error_message')}")
        return None
    return (payload.get("data") or {}).get("url")
