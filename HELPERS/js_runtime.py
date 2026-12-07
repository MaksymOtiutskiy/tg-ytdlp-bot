"""
JavaScript runtime for yt-dlp's YouTube challenge solver (EJS).

Since late 2025 YouTube hides most formats behind a JavaScript "n" / signature challenge.
yt-dlp solves it with the yt-dlp-ejs scripts (installed with yt-dlp[default]) run by an
external JS runtime. yt-dlp enables only "deno" by default, so a host that has Node.js
(>= 22), QuickJS or Bun but no Deno gets "Only images are available" / no audio formats.

Here every supported runtime is enabled; yt-dlp picks the highest-priority one that is
actually installed (deno, node, quickjs, bun).

Settings (Config attribute or environment variable of the same name):
  YTDLP_JS_RUNTIMES        comma separated, optional path after a colon,
                           e.g. "node" or "deno:/opt/deno/bin/deno,node" (default: all)
  YTDLP_REMOTE_COMPONENTS  e.g. "ejs:github" to let yt-dlp fetch the solver scripts when the
                           yt-dlp-ejs package is missing or too old (default: none)
"""
import os

from CONFIG.config import Config

DEFAULT_RUNTIMES = ("deno", "node", "quickjs", "bun")


def _setting(name):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    if value in (None, ""):
        return None
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [v.strip() for v in str(value).split(",") if v.strip()]


def runtimes() -> dict:
    """js_runtimes option for yt_dlp.YoutubeDL: {name: {'path': ...}}."""
    result = {}
    for item in _setting("YTDLP_JS_RUNTIMES") or DEFAULT_RUNTIMES:
        name, _, path = item.partition(":")
        # Windows paths ("node:C:\\node\\node.exe") keep their drive letter
        name = name.strip().lower()
        if not name:
            continue
        result[name] = {"path": path.strip()} if path.strip() else {}
    return result


def remote_components() -> list:
    return _setting("YTDLP_REMOTE_COMPONENTS") or []


def apply(ytdl_opts: dict) -> dict:
    """Enable the JS runtimes (and allowed remote components) unless the options already set them."""
    if not ytdl_opts.get("js_runtimes"):
        ytdl_opts["js_runtimes"] = runtimes()
    components = remote_components()
    if components and not ytdl_opts.get("remote_components"):
        ytdl_opts["remote_components"] = components
    return ytdl_opts


def cli_args() -> list:
    """Same for the yt-dlp command line."""
    args = []
    for name, cfg in runtimes().items():
        args += ["--js-runtimes", f"{name}:{cfg['path']}" if cfg.get("path") else name]
    for component in remote_components():
        args += ["--remote-components", component]
    return args
