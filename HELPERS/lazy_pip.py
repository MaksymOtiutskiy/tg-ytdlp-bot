"""
Optional libraries installed on first use instead of shipping them with every install.

Only what the chosen setup needs ends up on disk: the OpenAI client for OpenAI-compatible providers
(Groq, OpenRouter, NVIDIA, Gemini...), the Anthropic client only with AI_PROVIDER=anthropic, the
WebAssembly runtime only when the agent runs code, the voice library when the persona speaks, the
Google login library only for a persona in Google Docs with a service account. Turn it off with AUTO_INSTALL=0 (then install them
yourself: see requirements-optional.txt).
"""
import importlib
import importlib.util
import os
import subprocess
import sys
import threading

from HELPERS.logger import logger

# import name -> pip requirement (kept in step with requirements-optional.txt)
PACKAGES = {
    "openai": "openai>=1.60,<4",
    "anthropic": "anthropic>=2.17,<3",
    "wasmtime": "wasmtime>=51,<52",
    "edge_tts": "edge-tts>=7",            # voice replies without a key
    "google.auth": "google-auth>=2.20,<3",  # persona in Google Docs via a service account
}

_lock = threading.Lock()
_failed = set()


def enabled() -> bool:
    return str(os.environ.get("AUTO_INSTALL", "1")).strip().lower() not in ("0", "off", "no", "false")


def present(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):  # "google.auth" without the "google" package at all
        return False


def need(name: str) -> bool:
    """Make sure `name` can be imported, installing it once if missing. True when it is there."""
    if present(name):
        return True
    if not enabled() or name in _failed or name not in PACKAGES:
        return False
    with _lock:
        if present(name):
            return True
        logger.info(f"[PIP] installing {PACKAGES[name]} (first use)")
        try:
            result = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                                     "--no-cache-dir", PACKAGES[name]], capture_output=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as e:
            logger.warning(f"[PIP] {name} not installed: {e}")
            _failed.add(name)
            return False
        if result.returncode != 0:
            logger.warning(f"[PIP] {name} not installed: {result.stderr.decode(errors='replace')[-300:]}")
            _failed.add(name)
            return False
        importlib.invalidate_caches()
        ok = present(name)
        logger.info(f"[PIP] {name} {'ready' if ok else 'still missing'}")
        if not ok:
            _failed.add(name)
        return ok


def prefetch(*names):
    """Install in the background now, so the first real use does not wait."""
    missing = [n for n in names if n and not present(n)]
    if missing and enabled():
        threading.Thread(target=lambda: [need(n) for n in missing], daemon=True, name="lazy-pip").start()
