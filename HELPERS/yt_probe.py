"""
YouTube without cookies from a server.

YouTube asks "Sign in to confirm you're not a bot" for some of its player clients when the request comes
from a data-centre address (Render, VPS), while other clients still get through. At startup (and every
few hours) this module tries the clients on a public test video and remembers the first one that works;
YouTube downloads then use it, so no cookies are needed. At home (normal address) the default works
and nothing is changed.

Settings: YOUTUBE_PROBE (on by default), YOUTUBE_PROBE_URL, YOUTUBE_PROBE_HOURS (6).
"""
import threading
import time

from CONFIG.config import Config
from HELPERS.logger import logger

# None = yt-dlp's own choice; the rest are single player clients, most likely to pass first
CLIENTS = (None, "tv_simply", "tv", "web_safari", "mweb", "android_vr", "web_embedded", "tv_embedded", "ios")

_best = None          # client that works here, None = default is fine
_default_ok = None    # did the default pass the last probe
_checked_at = 0.0
_lock = threading.Lock()
_started = False


def _try(client, url) -> str:
    """'' if this client gets real video formats here, otherwise a short error."""
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True,
            "socket_timeout": 20, "cachedir": False}
    if client:
        opts["extractor_args"] = {"youtube": {"player_client": [client]}}
    try:
        from HELPERS import js_runtime
        js_runtime.apply(opts)
    except Exception:
        pass
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        formats = [f for f in (info or {}).get("formats") or []
                   if f.get("vcodec") not in (None, "none") and f.get("url") and "storyboard" not in str(f.get("format_note"))]
        return "" if formats else "no video formats"
    except Exception as e:
        return str(e).replace("\n", " ")[:160]


def probe():
    """Try the clients once; remember the first that works."""
    global _best, _default_ok, _checked_at
    url = getattr(Config, "YOUTUBE_PROBE_URL", None) or "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    found, default_ok = None, False
    for client in CLIENTS:
        error = _try(client, url)
        name = client or "default"
        if not error:
            logger.info(f"[YT-PROBE] {name}: works")
            if client is None:
                default_ok = True
            else:
                found = client
            break
        logger.info(f"[YT-PROBE] {name}: {error}")
    with _lock:
        _best, _default_ok, _checked_at = found, default_ok, time.time()
    if default_ok:
        logger.info("[YT-PROBE] YouTube works here as is")
    elif found:
        logger.info(f"[YT-PROBE] YouTube will use player client '{found}' (no cookies needed)")
    else:
        logger.warning("[YT-PROBE] no client got through: YouTube needs cookies or another address here")


def _loop():
    hours = float(getattr(Config, "YOUTUBE_PROBE_HOURS", 6) or 6)
    while True:
        try:
            probe()
        except Exception as e:
            logger.warning(f"[YT-PROBE] failed: {e}")
        time.sleep(max(0.5, hours) * 3600)


def start():
    """Background probe; safe to call more than once."""
    global _started
    if _started or not getattr(Config, "YOUTUBE_PROBE", True):
        return
    _started = True
    threading.Thread(target=_loop, daemon=True, name="yt-probe").start()


def recheck_soon():
    """After a sign-in error: probe again in the background (at most every 10 minutes)."""
    if time.time() - _checked_at > 600:
        threading.Thread(target=probe, daemon=True, name="yt-probe-now").start()


def apply(ytdl_opts: dict) -> dict:
    """Use the client that works here, unless the options already pick one."""
    client = _best
    if not client:
        return ytdl_opts
    args = ytdl_opts.setdefault("extractor_args", {})
    yt = args.setdefault("youtube", {})
    if not yt.get("player_client"):
        yt["player_client"] = [client]
    return ytdl_opts


def cli_args() -> list:
    """Same for the yt-dlp command line."""
    return ["--extractor-args", f"youtube:player_client={_best}"] if _best else []
