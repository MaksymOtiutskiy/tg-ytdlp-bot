"""
AI agent: when a download fails, or someone asks for something the bot has no command for, the model
works step by step with a fixed set of safe tools and keeps what worked as a recipe for next time.

Tools (nothing else is possible):
  try_download  yt-dlp / gallery-dl with one of the listed variants, into the job folder
  fetch_page    read a public web page: text and the media links in it
  web_search    search the web (Bing)
  run_python    Python in the WebAssembly sandbox (HELPERS/agent_sandbox.py): only agent/workspace;
                with Docker (HELPERS/sandbox_docker.py) python3 in a throwaway container that sees only the job folder
  run_shell     only with Docker: any shell command in that container (no network unless AGENT_DOCKER_NETWORK=on)
  install_package  a pure-Python wheel from PyPI (checked by its SHA-256) for run_python
  ffmpeg        ffmpeg on files of the job folder only (no URLs, no filters that open other files)
  speak         text to speech into the job folder (HELPERS/voice_out.py)
  list_files    files in the job folder
  send_file     send a file from the job folder to the chat
  send_voice / send_circle  an audio file as a voice message / a round video message
  save_recipe   remember a way that worked
  finish        the final short message to the chat

Guards: only public internet addresses (no home network), files only inside agent/workspace (the bot's
own code and settings are out of reach), limited steps, one job per chat, a per-hour cap.

Recipes live in MongoDB (state_store) or agent/recipes.json; /recipes shows them to the owner and
every new one is posted to the log channel, so the good ones can be moved into the code.

Settings: AGENT_ENABLED (on with the AI), AGENT_MAX_STEPS (6), AGENT_PER_HOUR (10), AGENT_MAX_FILE_MB (200),
AGENT_SANDBOX (auto: Docker when it is there, else WASI; docker; wasi), AGENT_DOCKER_IMAGE, AGENT_DOCKER_NETWORK.
"""
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from urllib.parse import urljoin, urlparse

from CONFIG.config import Config
from HELPERS.logger import logger
from HELPERS import agent_sandbox
from HELPERS import sandbox_docker
from HELPERS import ai_prompts as P

WORKSPACE = agent_sandbox.WORKSPACE
RECIPES_FILE = os.path.join(agent_sandbox.ROOT, "agent", "recipes.json")
_KV_KEY = "agent_recipes"

_lock = threading.RLock()
_busy = set()            # chats with a running job
_runs = []               # start times, for the hourly cap
_site_failed = {}        # site -> time the agent last gave up on it
PACKAGES = os.path.join(WORKSPACE, ".pkgs")   # pure-Python packages for the sandbox (/work/.pkgs)


def _msg(chat_id, key, **kwargs):
    from CONFIG.messages import safe_get_messages
    text = getattr(safe_get_messages(chat_id), key, None) or getattr(safe_get_messages(None, "en"), key, key)
    return text.format(**kwargs) if kwargs else text


def _cfg(name, default):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return default if value in (None, "") else value


def enabled() -> bool:
    from HELPERS import ai_client
    flag = str(_cfg("AGENT_ENABLED", "1")).lower() not in ("0", "false", "no", "off")
    return flag and ai_client.configured()


# ---------------------------------------------------------------------------
# Safety helpers
# ---------------------------------------------------------------------------

def public_url(url: str) -> bool:
    """http(s) URL whose host resolves only to public internet addresses."""
    try:
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return False
        infos = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80))
        return bool(infos) and all(ipaddress.ip_address(info[4][0].split("%")[0]).is_global for info in infos)
    except Exception:
        return False


def site_of(url: str) -> str:
    host = (urlparse(url or "").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _inside(job_dir: str, path: str):
    """Real path of a file inside the job folder, or None (no '..', no links out, no other folders)."""
    path = (path or "").replace("\\", "/")
    if path.startswith("/work/"):
        full = os.path.join(WORKSPACE, path[len("/work/"):])
    else:
        full = os.path.join(job_dir, path.lstrip("/"))
    real = os.path.realpath(full)
    root = os.path.realpath(job_dir)
    if os.path.commonpath([real, root]) != root or os.path.islink(full) or not os.path.isfile(real):
        return None
    return real


def _files(job_dir):
    out = []
    for base, dirs, names in os.walk(job_dir):
        dirs[:] = [d for d in dirs if d != ".pkgs"]   # installed packages are not results
        for name in names:
            full = os.path.join(base, name)
            if not os.path.islink(full) and not name.endswith((".part", ".ytdl")):
                out.append((os.path.relpath(full, job_dir).replace("\\", "/"), os.path.getsize(full)))
    return out


# ---------------------------------------------------------------------------
# Recipes
# ---------------------------------------------------------------------------

def load_recipes() -> list:
    try:
        from HELPERS import state_store
        if state_store.enabled():
            return list(state_store.kv_get(_KV_KEY, []) or [])
    except Exception:
        pass
    try:
        with open(RECIPES_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_recipes(recipes):
    try:
        from HELPERS import state_store
        if state_store.enabled():
            state_store.kv_set(_KV_KEY, recipes)
            return
    except Exception as e:
        logger.warning(f"[AGENT] recipes to MongoDB failed: {e}")
    os.makedirs(os.path.dirname(RECIPES_FILE), exist_ok=True)
    with open(RECIPES_FILE, "w", encoding="utf-8") as f:
        json.dump(recipes, f, ensure_ascii=False, indent=1)


def add_recipe(site, problem, steps, note="") -> dict:
    with _lock:
        recipes = load_recipes()
        key = json.dumps(steps, sort_keys=True, ensure_ascii=False)
        for r in recipes:
            if r.get("site") == site and json.dumps(r.get("steps"), sort_keys=True, ensure_ascii=False) == key:
                r["successes"] = r.get("successes", 0) + 1
                r["last_used"] = int(time.time())
                _save_recipes(recipes)
                return r
        recipe = {"id": max([r.get("id", 0) for r in recipes] + [0]) + 1, "site": site, "problem": problem[:200],
                  "steps": steps, "note": note[:300], "successes": 1, "failures": 0,
                  "created": int(time.time()), "last_used": int(time.time())}
        recipes.append(recipe)
        _save_recipes(recipes)
    _announce(recipe)
    return recipe


def _mark(recipe_id, ok: bool):
    with _lock:
        recipes = load_recipes()
        for r in recipes:
            if r.get("id") == recipe_id:
                r["successes" if ok else "failures"] = r.get("successes" if ok else "failures", 0) + 1
                r["last_used"] = int(time.time())
        _save_recipes(recipes)


def delete_recipe(recipe_id) -> bool:
    with _lock:
        recipes = load_recipes()
        left = [r for r in recipes if r.get("id") != recipe_id]
        _save_recipes(left)
    return len(left) != len(recipes)


def recipes_for(site):
    return sorted([r for r in load_recipes() if r.get("site") == site and r.get("failures", 0) <= r.get("successes", 0) + 1],
                  key=lambda r: -r.get("successes", 0))


def format_recipe(r, chat_id=None) -> str:
    steps = "; ".join(f"{s.get('tool')} {json.dumps(s.get('args', {}), ensure_ascii=False)}" for s in r.get("steps", []))
    text = _msg(chat_id, "AGENT_RECIPE_MSG", id=r.get("id"), site=r.get("site") or "*", ok=r.get("successes", 0),
                fail=r.get("failures", 0), problem=r.get("problem", ""), steps=steps)
    return text + (_msg(chat_id, "AGENT_RECIPE_NOTE_MSG", note=r["note"]) if r.get("note") else "")


def _announce(recipe):
    try:
        from HELPERS.logger import get_log_channel, safe_send_message
        safe_send_message(get_log_channel("general"), _msg(None, "AGENT_NEW_RECIPE_MSG", recipe=format_recipe(recipe)))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

YT_CLIENTS = ("tv", "tv_simply", "web_safari", "mweb", "android_vr", "ios", "web_embedded")
VARIANTS = ["default", "impersonate", "generic", "audio", "first_item"] + [f"yt_{c}" for c in YT_CLIENTS]


def _variant_opts(variant):
    if variant == "impersonate":
        from yt_dlp.networking.impersonate import ImpersonateTarget
        return {"impersonate": ImpersonateTarget("chrome")}
    if variant == "generic":
        return {"force_generic_extractor": True}
    if variant == "audio":
        return {"format": "ba/b"}
    if variant == "first_item":
        return {"playlist_items": "1"}
    if variant.startswith("yt_") and variant[3:] in YT_CLIENTS:
        return {"extractor_args": {"youtube": {"player_client": [variant[3:]]}}}
    return {}


def tool_try_download(job, url="", tool="yt-dlp", variant="default", **_):
    if not public_url(url):
        return "refused: only public http(s) links"
    max_mb = int(_cfg("AGENT_MAX_FILE_MB", 200))
    before = {name for name, _ in _files(job["dir"])}
    if tool == "gallery-dl":
        try:
            proc = subprocess.run([sys.executable, "-m", "gallery_dl", "-D", job["dir"], "--range", "1-10",
                                   "--filesize-max", f"{max_mb}M", url],
                                  capture_output=True, text=True, timeout=180, cwd=job["dir"])
            log = (proc.stderr or proc.stdout or "")[-600:]
        except subprocess.TimeoutExpired:
            log = "timeout"
    elif tool == "yt-dlp":
        if variant not in VARIANTS:
            return f"unknown variant; use one of: {', '.join(VARIANTS)}"
        import yt_dlp
        opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 30,
                "outtmpl": os.path.join(job["dir"], "%(title).60B [%(id)s].%(ext)s"),
                "max_filesize": max_mb << 20, "format": "bv*+ba/b", "merge_output_format": "mp4",
                "cachedir": False}
        opts.update(_variant_opts(variant))
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            log = "done"
        except Exception as e:
            log = str(e).replace("\n", " ")[-600:]
    else:
        return "tool must be yt-dlp or gallery-dl"
    new = [(n, s) for n, s in _files(job["dir"]) if n not in before]
    if new:
        job["downloads"].append({"tool": "try_download", "args": {"tool": tool, "variant": variant}})
        return "files: " + ", ".join(f"{n} ({s // 1024} KB)" for n, s in new)
    return f"nothing downloaded: {log}"


_MEDIA_RE = re.compile(r"""(?:src|href|content|data-src)\s*=\s*["']([^"']+\.(?:mp4|webm|m3u8|mov|mp3|m4a|jpg|jpeg|png|gif|webp)(?:\?[^"']*)?)["']""", re.I)
_OG_RE = re.compile(r"""<meta[^>]+(?:property|name)=["'](og:video(?::url|:secure_url)?|og:image|twitter:player:stream)["'][^>]+content=["']([^"']+)""", re.I)
_IFRAME_RE = re.compile(r"""<iframe[^>]+src=["']([^"']+)""", re.I)


def tool_fetch_page(job, url="", **_):
    if not public_url(url):
        return "refused: only public http(s) links"
    import requests
    try:
        resp = requests.get(url, timeout=20, stream=True, allow_redirects=True,
                            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131 Safari/537.36"})
        if not public_url(resp.url):
            return "refused: redirected to a private address"
        raw = resp.raw.read(1_500_000, decode_content=True)
        html = raw.decode(resp.encoding or "utf-8", errors="replace")
    except Exception as e:
        return f"failed: {e}"[:300]
    links = []
    for _, link in _OG_RE.findall(html):
        links.append(urljoin(resp.url, link))
    links += [urljoin(resp.url, m) for m in _MEDIA_RE.findall(html)]
    links += ["iframe " + urljoin(resp.url, m) for m in _IFRAME_RE.findall(html)]
    title = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [None, ""])[1].strip()[:200]
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
    with open(os.path.join(job["dir"], "page.html"), "w", encoding="utf-8") as f:
        f.write(html)
    seen = list(dict.fromkeys(links))[:25]
    return (f"status {resp.status_code}, title: {title}\nmedia links:\n" + "\n".join(seen) +
            f"\ntext: {text[:2500]}\n(full HTML saved as page.html for run_python)")


def tool_web_search(job, query="", **_):
    """Bing results page (DuckDuckGo answers bots with a challenge)."""
    import base64
    import html as html_lib
    import requests
    from urllib.parse import parse_qs
    try:
        resp = requests.get("https://www.bing.com/search", params={"q": query[:200]}, timeout=20,
                            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
                                     "Accept-Language": "uk,en;q=0.8"})
    except Exception as e:
        return f"failed: {e}"[:300]
    out = []
    for block in re.findall(r'<li class="b_algo".*?</li>', resp.text, re.S)[:8]:
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        href, title = html_lib.unescape(m.group(1)), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        u = parse_qs(urlparse(href).query).get("u", [""])[0]
        if u.startswith("a1"):
            try:
                href = base64.urlsafe_b64decode(u[2:] + "=" * (-len(u[2:]) % 4)).decode()
            except Exception:
                pass
        out.append(f"{html_lib.unescape(title)} - {href}")
    return "\n".join(out) or "no results"


def use_docker() -> bool:
    """AGENT_SANDBOX: auto/docker = the Docker sandbox when the daemon answers, wasi = never."""
    mode = str(_cfg("AGENT_SANDBOX", "auto")).lower()
    if mode == "wasi":
        return False
    ok = sandbox_docker.available()
    if not ok and mode == "docker":
        logger.warning("[AGENT] AGENT_SANDBOX=docker but Docker is not available; using the WASI sandbox")
    return ok


def sandbox_tools_prompt() -> str:
    if use_docker():
        net = P.AGENT_DOCKER_NET_ON if sandbox_docker.network_on() else P.AGENT_DOCKER_NET_OFF
        return P.AGENT_TOOLS_DOCKER % net
    return P.AGENT_TOOLS_WASI


def tool_run_shell(job, command="", **_):
    if not use_docker():
        return "unknown tool run_shell"
    if not isinstance(command, str) or not command.strip():
        return "command must be a non-empty string"
    return sandbox_docker.run(job["dir"], command[:20000])


def tool_run_python(job, code="", **_):
    if use_docker():
        return sandbox_docker.run_python(job["dir"], code)
    rel = os.path.relpath(job["dir"], WORKSPACE).replace("\\", "/")
    prelude = f"import os, sys\nsys.path.insert(0, '/work/.pkgs')\nos.chdir('/work/{rel}')\n"
    return agent_sandbox.run_python(prelude + code)


def tool_list_files(job, **_):
    files = _files(job["dir"])
    return "\n".join(f"{n} ({s // 1024} KB)" for n, s in files) or "empty"


def _count_sent(job):
    job["sent"] += 1
    if job["sent"] == 1:  # the file is the answer: the download's status message goes away
        from HELPERS.group_helpers import drop_status
        drop_status(job["message"].chat.id, job["message"].id)


def tool_send_file(job, path="", caption="", **_):
    real = _inside(job["dir"], path)
    if not real:
        return "refused: no such file in the job folder"
    size = os.path.getsize(real)
    if size > int(_cfg("AGENT_MAX_FILE_MB", 200)) << 20 or size == 0:
        return "refused: file is empty or too big"
    app, message = job["app"], job["message"]
    kwargs = {"reply_to_message_id": message.id}
    thread_id = getattr(message, "message_thread_id", None)
    if thread_id:
        kwargs["message_thread_id"] = thread_id
    ext = os.path.splitext(real)[1].lower()
    caption = (caption or "")[:900]
    try:
        if ext in (".mp4", ".mov", ".webm", ".mkv"):
            app.send_video(message.chat.id, real, caption=caption, supports_streaming=True, **kwargs)
        elif ext in (".jpg", ".jpeg", ".png", ".webp"):
            app.send_photo(message.chat.id, real, caption=caption, **kwargs)
        elif ext in (".mp3", ".m4a", ".ogg", ".opus"):
            app.send_audio(message.chat.id, real, caption=caption, **kwargs)
        elif ext == ".gif":
            app.send_animation(message.chat.id, real, caption=caption, **kwargs)
        else:
            app.send_document(message.chat.id, real, caption=caption, **kwargs)
    except Exception as e:
        return f"send failed: {e}"[:300]
    _count_sent(job)
    return "sent"


def tool_save_recipe(job, problem="", steps=None, note="", site=None, **_):
    if not isinstance(steps, list) or not steps:
        return "steps must be a non-empty list of {tool, args}"
    clean = [{"tool": str(s.get("tool", ""))[:30], "args": s.get("args", {}) if isinstance(s.get("args"), dict) else {}}
             for s in steps[:8] if isinstance(s, dict)]
    recipe = add_recipe(site or job.get("site") or "", problem or job["task"][:200], clean, note)
    job["saved"] = True
    return f"saved as #{recipe['id']}"


def tool_install_package(job, name="", **_):
    """A pure-Python wheel (py3-none-any) from PyPI, checked by its SHA-256, unpacked into agent/workspace/.pkgs."""
    import hashlib
    import io
    import urllib.request
    import zipfile
    name = (name or "").strip()
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$", name):
        return "refused: bad package name"
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=30) as r:
            info = json.load(r)
        wheels = [u for u in info.get("urls", []) if u.get("packagetype") == "bdist_wheel"
                  and re.search(r"-(py3|py2\.py3)-none-any\.whl$", u.get("filename", ""))]
        if not wheels:
            return "refused: no pure-Python wheel (packages with compiled parts cannot run in the sandbox)"
        wheel = wheels[0]
        if wheel.get("size", 0) > 30 << 20:
            return "refused: package too big"
        with urllib.request.urlopen(wheel["url"], timeout=120) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != wheel.get("digests", {}).get("sha256"):
            return "refused: checksum mismatch"
        # the Docker sandbox sees only the job folder: packages go to its .pkgs (on PYTHONPATH there)
        target = os.path.join(job["dir"], ".pkgs") if use_docker() else PACKAGES
        os.makedirs(target, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for member in z.namelist():
                if member.startswith(("/", "\\")) or ".." in member.split("/"):
                    return "refused: unsafe archive"
            z.extractall(target)
        requires = [x.split(";")[0].strip() for x in (info.get("info", {}).get("requires_dist") or [])
                    if "extra ==" not in x]
        logger.info(f"[AGENT] installed {name} {info.get('info', {}).get('version')}")
        return f"installed {name} {info.get('info', {}).get('version')}" + (
            f"; it needs: {', '.join(requires[:10])} (install them too if import fails)" if requires else "")
    except Exception as e:
        return f"install failed: {e}"[:300]


_FFMPEG_BLOCKED = re.compile(r"://|^(https?|ftp|tcp|udp|rtmp|rtsp|file|pipe|concat|subfile|data|crypto|tls|unix):|"
                             r"\bmovie=|\bamovie=|sendcmd|zmq|\bfilename=|\btextfile=|\bfontfile=", re.IGNORECASE)


def tool_ffmpeg(job, args=None, **_):
    """ffmpeg with the job folder as the current folder; every file argument must stay inside it."""
    from HELPERS import voice_out
    if not isinstance(args, list) or not args or len(args) > 80:
        return "args must be a list of strings"
    args = [str(a) for a in args]
    for arg in args:
        if _FFMPEG_BLOCKED.search(arg):
            return f"refused: {arg[:60]} (only files of the task folder)"
        # absolute paths, drive letters and ".." could reach outside the task folder (the current folder)
        if re.match(r"^[A-Za-z]:|^[\\/~]", arg) or ".." in re.split(r"[\\/]", arg):
            return f"refused: {arg[:60]} (use file names of the task folder)"
    ffmpeg = voice_out._ffmpeg()
    if not ffmpeg:
        return "ffmpeg not available"
    try:
        result = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-y", *args], cwd=job["dir"],
                                capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        return "time limit"
    out = result.stderr.decode(errors="replace")[-1500:]
    return f"[exit {result.returncode}]\n{out}\nfiles: {tool_list_files(job)}"


def tool_speak(job, text="", voice="", file="speech", **_):
    from HELPERS import voice_out
    name = re.sub(r"[^\w-]", "", file or "speech")[:40] or "speech"
    path = voice_out.synthesize(text, job["dir"], voice=voice, name=name)
    return f"saved {os.path.basename(path)}" if path else "speech failed (no TTS backend)"


def _send_spoken(job, path, kind):
    from HELPERS import voice_out
    real = _inside(job["dir"], path)
    if not real:
        return "refused: no such file in the job folder"
    message = job["message"]
    ok = voice_out.send_spoken(job["app"], message.chat.id, "", kind=kind, reply_to=message.id,
                               thread_id=getattr(message, "message_thread_id", None), audio_path=real)
    if ok:
        _count_sent(job)
    return "sent" if ok else "send failed"


def tool_send_voice(job, path="", **_):
    return _send_spoken(job, path, "voice")


def tool_send_circle(job, path="", **_):
    return _send_spoken(job, path, "circle")


TOOLS = {"try_download": tool_try_download, "fetch_page": tool_fetch_page, "web_search": tool_web_search,
         "run_python": tool_run_python, "run_shell": tool_run_shell, "list_files": tool_list_files, "send_file": tool_send_file,
         "save_recipe": tool_save_recipe, "install_package": tool_install_package, "ffmpeg": tool_ffmpeg,
         "speak": tool_speak, "send_voice": tool_send_voice, "send_circle": tool_send_circle}




def _parse_call(raw: str):
    raw = (raw or "").strip()
    start = raw.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(raw)):
            if raw[i] == "{":
                depth += 1
            elif raw[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        data = json.loads(raw[start:i + 1])
                        if isinstance(data, dict) and data.get("tool"):
                            return data
                    except ValueError:
                        pass
                    break
        start = raw.find("{", start + 1)
    return None


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

def can_start(chat_id) -> bool:
    if not enabled():
        return False
    now = time.time()
    with _lock:
        _runs[:] = [t for t in _runs if now - t < 3600]
        return chat_id not in _busy and len(_runs) < int(_cfg("AGENT_PER_HOUR", 10))


def site_recently_failed(site) -> bool:
    return time.time() - _site_failed.get(site, 0) < 6 * 3600


def _send_text(app, message, text):
    try:
        kwargs = {"reply_to_message_id": message.id}
        if getattr(message, "message_thread_id", None):
            kwargs["message_thread_id"] = message.message_thread_id
        app.send_message(message.chat.id, text, **kwargs)
        try:
            from HELPERS import ai_buddy
            ai_buddy._remember(message.chat.id, ai_buddy._persona_name() or P.YOU, text, own=True)
        except Exception:
            pass
    except Exception as e:
        logger.warning(f"[AGENT] send text failed: {e}")


def _say(app, message, text):
    """The outcome in the download's status message when there is one, else a new message."""
    if not text:
        return
    from HELPERS.group_helpers import say_in_status
    if say_in_status(message, text, keep=False):
        try:
            from HELPERS import ai_buddy
            ai_buddy._remember(message.chat.id, ai_buddy._persona_name() or P.YOU, text, own=True)
        except Exception:
            pass
        return
    _send_text(app, message, text)


def _replay(job, recipe) -> bool:
    """Repeat a saved recipe without the model (download steps only)."""
    for step in recipe.get("steps", []):
        if step.get("tool") != "try_download":
            return False
        result = tool_try_download(job, url=job["url"], **step.get("args", {}))
        logger.info(f"[AGENT] recipe #{recipe.get('id')} {step.get('args')}: {result[:150]}")
    files = [n for n, _ in _files(job["dir"]) if not n.endswith(".html")]
    for name in files[:10]:
        tool_send_file(job, path=name)
    return job["sent"] > 0


def _run(job, fallback_text):
    app, message = job["app"], job["message"]
    chat_id = message.chat.id
    try:
        # 1) a recipe that already worked on this site: no model calls
        for recipe in recipes_for(job["site"]) if job["url"] else []:
            if _replay(job, recipe):
                _mark(recipe["id"], True)
                logger.info(f"[AGENT] {chat_id} solved by recipe #{recipe['id']}")
                return
            _mark(recipe["id"], False)
        # 2) the model with tools
        max_steps = int(_cfg("AGENT_MAX_STEPS", 6))
        from HELPERS import ai_client
        known = "\n".join(format_recipe(r) for r in recipes_for(job["site"])[:3]) if job["site"] else ""
        messages = [{"role": "user", "content": job["task"] + (P.AGENT_KNOWN.format(known=known) if known else "")}]
        final = ""
        system = P.AGENT_SYSTEM % (", ".join(VARIANTS), sandbox_tools_prompt(), max_steps, P.language_name())
        for step in range(max_steps):
            raw = ai_client.complete(system, messages)
            call = _parse_call(raw)
            if not call:
                final = (raw or "").strip()[:600]
                break
            name, args = str(call.get("tool")), call.get("args") or {}
            if name == "finish":
                final = str(args.get("text", ""))[:600]
                break
            func = TOOLS.get(name)
            result = func(job, **args) if func and isinstance(args, dict) else f"unknown tool {name}"
            logger.info(f"[AGENT] {chat_id} step {step + 1}: {name} {json.dumps(args, ensure_ascii=False)[:200]} -> {str(result)[:200]}")
            messages += [{"role": "assistant", "content": json.dumps(call, ensure_ascii=False)},
                         {"role": "user", "content": P.AGENT_RESULT.format(name=name, result=str(result)[:3500])}]
        else:
            # out of steps: send what was downloaded, if anything
            for name, _ in _files(job["dir"])[:5]:
                if not name.endswith(".html"):
                    tool_send_file(job, path=name)
        # a download that worked a non-standard way becomes a recipe even if the model forgot
        if job["sent"] and job["url"] and not job["saved"]:
            done = [d for d in job["downloads"] if d["args"] != {"tool": "yt-dlp", "variant": "default"}]
            if done:
                add_recipe(job["site"], job["problem"] or job["task"][:200], done[-1:], P.AGENT_AUTO_NOTE)
        if not job["sent"] and job["url"]:
            _site_failed[job["site"]] = time.time()
        if job["sent"]:
            # the file with its caption is the answer; a "here it is" text would only ping everyone again
            if final:
                logger.info(f"[AGENT] {chat_id} final words not sent (the file went out): {final[:150]}")
        else:
            _say(app, message, final or fallback_text)
    except Exception as e:
        logger.error(f"[AGENT] {chat_id} job failed: {e}")
        if fallback_text and not job["sent"]:
            _say(app, message, fallback_text)
    finally:
        shutil.rmtree(job["dir"], ignore_errors=True)
        with _lock:
            _busy.discard(chat_id)


def _start(app, message, task, url="", problem="", fallback_text=""):
    chat_id = message.chat.id
    with _lock:
        if chat_id in _busy:
            return False
        _busy.add(chat_id)
        _runs.append(time.time())
    job_dir = os.path.join(WORKSPACE, uuid.uuid4().hex[:10])
    os.makedirs(job_dir, exist_ok=True)
    job = {"app": app, "message": message, "task": task, "url": url, "site": site_of(url), "problem": problem,
           "dir": job_dir, "downloads": [], "sent": 0, "saved": False}
    logger.info(f"[AGENT] {chat_id} started: {task[:200]}")
    threading.Thread(target=_run, args=(job, fallback_text), daemon=True, name="ai-agent").start()
    return True


def start_failure(message, url, error_text, fallback_text) -> bool:
    """A download failed: try other ways in the background. False = not started (send the usual reply)."""
    from HELPERS.app_instance import get_app
    app = get_app()
    site = site_of(url)
    if not app or not url or not can_start(message.chat.id) or not public_url(url):
        return False
    if site_recently_failed(site) and not recipes_for(site):
        return False
    task = P.AGENT_FAILED_DOWNLOAD.format(url=url, error=error_text[-700:])
    return _start(app, message, task, url=url, problem=error_text[-200:], fallback_text=fallback_text)


def start_task(app, message, task) -> bool:
    """Someone asked for something the bot has no command for."""
    if not can_start(message.chat.id):
        return False
    asked = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    urls = re.findall(r"https?://\S+", asked)
    full = P.AGENT_TASK.format(task=task, asked=asked[:800])
    return _start(app, message, full, url=urls[0] if urls else "", problem=task[:200],
                  fallback_text=_msg(message.chat.id, "AGENT_GAVE_UP_MSG"))


def cleanup_workspace(max_age=7200):
    """Remove job folders left behind (crash, restart)."""
    try:
        for name in os.listdir(WORKSPACE):
            full = os.path.join(WORKSPACE, name)
            if name != ".pkgs" and os.path.isdir(full) and time.time() - os.path.getmtime(full) > max_age:
                shutil.rmtree(full, ignore_errors=True)
    except FileNotFoundError:
        pass


def recipes_command(app, message):
    """/recipes: list what the agent learned; /recipes del N removes one. Owner and admins only."""
    admins = getattr(Config, "ADMIN", []) or []
    user = getattr(getattr(message, "from_user", None), "id", None) or message.chat.id
    if int(user) not in [int(a) for a in (admins if isinstance(admins, (list, tuple, set)) else [admins])]:
        return
    parts = (message.text or "").split()
    if len(parts) >= 3 and parts[1] in ("del", "delete", "rm") and parts[2].isdigit():
        text = _msg(message.chat.id, "AGENT_RECIPE_DELETED_MSG" if delete_recipe(int(parts[2]))
                    else "AGENT_RECIPE_NOT_FOUND_MSG")
    else:
        chat_id = message.chat.id
        recipes = sorted(load_recipes(), key=lambda r: -r.get("successes", 0))
        text = _msg(chat_id, "AGENT_RECIPES_MSG", recipes="\n\n".join(format_recipe(r, chat_id) for r in recipes[:30])) \
            if recipes else _msg(chat_id, "AGENT_RECIPES_EMPTY_MSG")
        if not agent_sandbox.available() and not use_docker():
            text += _msg(chat_id, "AGENT_SANDBOX_OFF_MSG")
    app.send_message(message.chat.id, text[:4000])
