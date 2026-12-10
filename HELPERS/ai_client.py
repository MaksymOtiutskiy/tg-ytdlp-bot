"""
Thin client for the AI buddy: any OpenAI-compatible chat API or the Anthropic API.

Nothing is chosen by default - the owner sets:
  AI_PROVIDER   openai | anthropic   ("openai" = any OpenAI-compatible API: OpenAI, NVIDIA,
                                      OpenRouter, Groq, Together, a local Ollama/LM Studio, ...)
  AI_API_KEY    the key for that provider
  AI_MODEL      model id as the provider spells it
  AI_BASE_URL   optional; e.g. https://integrate.api.nvidia.com/v1, https://openrouter.ai/api/v1
  AI_FALLBACK_MODEL  optional; tried when the main model is rate limited (limits are per model)
  AI_REASONING  optional reasoning effort for OpenAI-compatible APIs ("none" turns thinking off on Groq
                qwen3, which saves most of the token budget); "none" by default for qwen on Groq
  AI_TPM        tokens per minute the provider allows (0 = unknown); spontaneous remarks wait for budget
  AI_DEEP_MODEL optional stronger (slower) OpenAI-compatible model for moments that deserve thought: someone
                talks to the bot directly, a video it watched. AI_DEEP_BASE_URL (default NVIDIA's free
                https://integrate.api.nvidia.com/v1), AI_DEEP_API_KEY (or NVIDIA_API_KEY), AI_DEEP_TIMEOUT
                seconds (60). When it fails or is late, the main model answers.
"""

import functools
import json
import os
import re
import threading
import time
from collections import deque

from CONFIG.config import Config
from HELPERS.logger import logger


def _cfg(name, default=None):
    value = getattr(Config, name, None)
    if value in (None, ""):
        value = os.environ.get(name)
    return value if value not in (None, "") else default


def provider():
    name = (_cfg("AI_PROVIDER", "") or "").strip().lower()
    if name in ("openai", "openai-compatible", "nvidia", "openrouter", "groq", "ollama", "together"):
        return "openai"
    if name in ("anthropic", "claude"):
        return "anthropic"
    return None


def _api_key():
    key = _cfg("AI_API_KEY")
    if key:
        return key
    if provider() == "anthropic":
        return os.environ.get("ANTHROPIC_API_KEY")
    return os.environ.get("OPENAI_API_KEY")


def model():
    return _cfg("AI_MODEL")


def configured() -> bool:
    """AI works only when provider, model and (except local servers) a key are set."""
    if not _cfg("AI_ENABLED", True) or str(_cfg("AI_ENABLED", "1")).lower() in ("0", "false", "no", "off"):
        return False
    if provider() is None or not model():
        return False
    if provider() == "openai" and _cfg("AI_BASE_URL") and not _api_key():
        return True  # local OpenAI-compatible server without auth
    return bool(_api_key())


@functools.lru_cache(maxsize=1)
def _openai():
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    from openai import OpenAI
    # with a fallback model a rate limit should switch models at once, not wait out the retry delay
    kwargs = {"api_key": _api_key() or "none", "timeout": 60.0, "max_retries": 0 if _cfg("AI_FALLBACK_MODEL") else 2}
    if _cfg("AI_BASE_URL"):
        kwargs["base_url"] = _cfg("AI_BASE_URL")
    return OpenAI(**kwargs)


def _deep_settings():
    name = _cfg("AI_DEEP_MODEL")
    if not name:
        return None
    base = _cfg("AI_DEEP_BASE_URL", "https://integrate.api.nvidia.com/v1")
    key = _cfg("AI_DEEP_API_KEY") or _cfg("NVIDIA_API_KEY")
    return (name, base, key) if key else None


@functools.lru_cache(maxsize=1)
def _deep_client():
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    from openai import OpenAI
    _, base, key = _deep_settings()
    return OpenAI(api_key=key, base_url=base, timeout=float(_cfg("AI_DEEP_TIMEOUT", 60) or 60), max_retries=0)


@functools.lru_cache(maxsize=1)
def _anthropic():
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("anthropic")
    import anthropic
    kwargs = {"api_key": _api_key(), "timeout": 60.0, "max_retries": 2}
    if _cfg("AI_BASE_URL"):
        kwargs["base_url"] = _cfg("AI_BASE_URL")
    return anthropic.Anthropic(**kwargs)


_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _strip_thinking(text: str) -> str:
    text = _THINK_RE.sub("", text or "")
    if text.lstrip().startswith("<think>") and "</think>" not in text:
        return ""  # thinking ran out of tokens before an answer: better silent than the raw thoughts
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.strip()


# ---------------------------------------------------------------------------
# Token budget: tokens used in the last minute, from the usage the API reports
# ---------------------------------------------------------------------------

_usage = deque()  # (time, tokens)
_usage_lock = threading.Lock()


class _RateLimited(Exception):
    pass


def _record(tokens):
    if tokens:
        with _usage_lock:
            _usage.append((time.time(), int(tokens)))


def recent_tokens() -> int:
    now = time.time()
    with _usage_lock:
        while _usage and now - _usage[0][0] > 60:
            _usage.popleft()
        return sum(t for _, t in _usage)


def budget_ok(share=0.6) -> bool:
    """False when the last minute already used more than `share` of AI_TPM (always True if unknown)."""
    tpm = int(_cfg("AI_TPM", 0) or 0)
    return tpm <= 0 or recent_tokens() < tpm * share


import contextlib
import contextvars

_deep = contextvars.ContextVar("ai_deep", default=False)


@contextlib.contextmanager
def deep():
    """Within this block the model may think before answering (someone talks to the bot directly):
    AI_REASONING_ADDRESSED: "default" = short thinking ("low") for qwen on Groq, the provider's own otherwise;
    any effort value ("low", "high"...) as is; "off" = never."""
    if str(_cfg("AI_REASONING_ADDRESSED", "default") or "").lower() in ("off", "0", "no", "false"):
        yield
        return
    token = _deep.set(True)
    try:
        yield
    finally:
        _deep.reset(token)


def complete(system: str, messages: list, max_tokens: int = None) -> str:
    """
    One reply for a conversation. `messages` is a list of {"role": "user"|"assistant", "content": str}.
    Returns '' on any error (the bot then just stays silent).
    """
    if not configured():
        return ""
    max_tokens = int(max_tokens or _cfg("AI_MAX_TOKENS", 2000) or 2000)
    if _deep.get():  # thinking comes out of the same token limit as the answer
        max_tokens = max(max_tokens, int(_cfg("AI_DEEP_MAX_TOKENS", 2500) or 2500))
    if _deep.get() and _deep_settings():
        name = _deep_settings()[0]
        started = time.time()
        try:
            text = _strip_thinking(_complete_openai(system, messages, max_tokens, name, client=_deep_client()))
            if text:
                logger.info(f"[AI] deep answer from {name} in {time.time() - started:.1f}s")
                return text
            logger.info(f"[AI] {name} gave nothing in {time.time() - started:.1f}s, the main model answers")
        except Exception as e:
            logger.warning(f"[AI] {name} failed in {time.time() - started:.1f}s ({str(e)[:120]}), the main model answers")
    models = [model()] + [m for m in [_cfg("AI_FALLBACK_MODEL")] if m and m != model()]
    for name in models:
        try:
            if provider() == "anthropic":
                return _strip_thinking(_complete_anthropic(system, messages, max_tokens, name))
            return _strip_thinking(_complete_openai(system, messages, max_tokens, name))
        except _RateLimited:
            logger.warning(f"[AI] Rate limited on {name} ({recent_tokens()} tokens in the last minute)")
        except Exception as e:  # provider-specific errors are logged inside
            logger.error(f"[AI] Request failed: {e}")
            return ""
    return ""


_no_reasoning = set()  # models that refused the reasoning parameter


def _reasoning(name):
    if _deep.get():
        value = str(_cfg("AI_REASONING_ADDRESSED", "default") or "default")
        if name in _no_reasoning:
            return None
        if value.lower() == "default":  # Groq's qwen thinks only with low/medium/high; others keep their own default
            return "low" if "groq.com" in str(_cfg("AI_BASE_URL", "")) and "qwen" in str(name).lower() else None
        return value
    value = _cfg("AI_REASONING")
    if value is None and "groq.com" in str(_cfg("AI_BASE_URL", "")) and "qwen" in str(name).lower():
        value = "none"
    if not value or name in _no_reasoning or str(value).lower() == "default":
        return None
    return value


def _complete_openai(system, messages, max_tokens, name=None, client=None) -> str:
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    import openai
    name = name or model()
    own = client is None  # the main provider: its tokens count against AI_TPM
    client = client or _openai()
    kwargs = {}
    extra = _cfg("AI_EXTRA_BODY")
    if extra:
        try:
            kwargs["extra_body"] = json.loads(extra) if isinstance(extra, str) else extra
        except ValueError:
            logger.warning("[AI] AI_EXTRA_BODY is not valid JSON, ignored")
    effort = _reasoning(name) if own else None
    if effort and "reasoning_effort" not in (kwargs.get("extra_body") or {}):
        kwargs["reasoning_effort"] = effort
    try:
        response = client.chat.completions.create(
            model=name,
            messages=[{"role": "system", "content": system}] + messages,
            max_tokens=max_tokens,
            temperature=float(_cfg("AI_TEMPERATURE", 0.9)),
            **kwargs,
        )
    except openai.AuthenticationError:
        logger.error("[AI] Invalid AI_API_KEY")
        return ""
    except openai.RateLimitError:
        if not own:
            return ""
        raise _RateLimited()
    except openai.APIStatusError as e:
        if effort and e.status_code == 400 and "reasoning" in str(e.message).lower():
            logger.info(f"[AI] {name} does not take reasoning_effort, asking without it")
            _no_reasoning.add(name)
            return _complete_openai(system, messages, max_tokens, name, None if own else client)
        logger.error(f"[AI] API error {e.status_code}: {e.message}")
        return ""
    except openai.APIConnectionError as e:
        logger.error(f"[AI] Connection error: {e}")
        return ""
    usage = getattr(response, "usage", None)
    if usage is not None:
        if own:
            _record(getattr(usage, "total_tokens", 0))
        cached = getattr(getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0) or 0
        logger.info(f"[AI] tokens {getattr(usage, 'prompt_tokens', 0)}+{getattr(usage, 'completion_tokens', 0)}"
                    f" (cached {cached}, {name}, {recent_tokens()}/min)")
    if not response.choices:
        return ""
    return response.choices[0].message.content or ""


def _complete_anthropic(system, messages, max_tokens, name=None) -> str:
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("anthropic")
    import anthropic
    kwargs = {}
    effort = _cfg("AI_EFFORT")
    if effort:
        kwargs["output_config"] = {"effort": effort}
    try:
        response = _anthropic().messages.create(
            model=name or model(),
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            **kwargs,
        )
    except anthropic.AuthenticationError:
        logger.error("[AI] Invalid AI_API_KEY")
        return ""
    except anthropic.RateLimitError:
        raise _RateLimited()
    except anthropic.APIStatusError as e:
        logger.error(f"[AI] API error {e.status_code}: {e.message}")
        return ""
    except anthropic.APIConnectionError as e:
        logger.error(f"[AI] Connection error: {e}")
        return ""
    usage = getattr(response, "usage", None)
    if usage is not None:
        _record(getattr(usage, "input_tokens", 0) + getattr(usage, "output_tokens", 0))
    if response.stop_reason == "refusal":
        logger.info("[AI] Model declined to answer")
        return ""
    return "".join(block.text for block in response.content if block.type == "text")


# Separate vision services: any OpenAI-compatible endpoint works; these are the presets.
# provider: (base URL, cheap default vision model)
VISION_PRESETS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-flash-lite-latest"),
    "groq": ("https://api.groq.com/openai/v1", "qwen/qwen3.8-27b"),
    "openrouter": ("https://openrouter.ai/api/v1", "openrouter/free"),
    "openai": ("https://api.openai.com/v1", "gpt-4.1-mini"),
    "mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
}
# key prefix -> provider, longest first (sk-or- before sk-)
_KEY_PREFIXES = (("sk-or-", "openrouter"), ("AIza", "gemini"), ("gsk_", "groq"), ("sk-", "openai"))


def _vision_key():
    return _cfg("AI_VISION_API_KEY") or _cfg("GEMINI_API_KEY")


def vision_provider():
    """AI_VISION_PROVIDER, else guessed from the key's prefix; None when there is no separate service."""
    name = (_cfg("AI_VISION_PROVIDER", "") or "").strip().lower()
    if name:
        return name
    key = _vision_key()
    if key:
        if not _cfg("AI_VISION_API_KEY"):  # only GEMINI_API_KEY is set
            return "gemini"
        for prefix, guess in _KEY_PREFIXES:
            if key.startswith(prefix):
                return guess
    return "custom" if _cfg("AI_VISION_BASE_URL") else ("gemini" if key else None)


def vision_separate() -> bool:
    """Pictures go to their own OpenAI-compatible service (a preset or AI_VISION_BASE_URL)."""
    return bool(_cfg("AI_VISION_BASE_URL") or _vision_key() or _cfg("AI_VISION_PROVIDER"))


def _vision_settings():
    """(provider, base URL, model) of the separate vision service; AI_VISION_BASE_URL / AI_VISION_MODEL win."""
    name = vision_provider()
    base, default = VISION_PRESETS.get(name, (None, None))
    return name, _cfg("AI_VISION_BASE_URL") or base, _cfg("AI_VISION_MODEL") or default


@functools.lru_cache(maxsize=1)
def _vision_client():
    from HELPERS.lazy_pip import need as _need_lib
    _need_lib("openai")
    from openai import OpenAI
    name, base, chosen = _vision_settings()
    if not base:
        logger.warning(f"[AI] vision provider '{name}' is unknown: set AI_VISION_BASE_URL")
    logger.info(f"[AI] vision uses {name} ({base}), model {chosen or model()}")
    return OpenAI(api_key=_vision_key() or "none", base_url=base, timeout=60.0, max_retries=1)


def see(prompt: str, jpeg: bytes, max_tokens: int = 120) -> str:
    """
    Describe a picture (JPEG bytes) with a vision model: AI_VISION_MODEL, or the main model when it can
    see (on Groq, qwen3.x can). AI_VISION_API_KEY (with AI_VISION_PROVIDER, or the provider guessed from the key)
    or AI_VISION_BASE_URL send pictures to another OpenAI-compatible service instead (see VISION_PRESETS), which
    keeps the chat model's token budget for talking. Returns '' when the model cannot see or anything fails.
    """
    import base64
    if not configured() or not jpeg:
        return ""
    separate = vision_separate()
    name = (_vision_settings()[2] if separate else _cfg("AI_VISION_MODEL")) or model()
    data = base64.b64encode(jpeg).decode()
    try:
        if separate:  # a separate (e.g. free) vision service, OpenAI-compatible
            response = _vision_client().chat.completions.create(
                model=name, max_tokens=max_tokens, temperature=0.2,
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + data}}]}])
            return _strip_thinking(response.choices[0].message.content or "") if response.choices else ""
        if provider() == "anthropic":
            response = _anthropic().messages.create(
                model=name, max_tokens=max_tokens,
                messages=[{"role": "user", "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
                    {"type": "text", "text": prompt}]}])
            usage = getattr(response, "usage", None)
            if usage is not None:
                _record(getattr(usage, "input_tokens", 0) + getattr(usage, "output_tokens", 0))
            return "".join(b.text for b in response.content if b.type == "text").strip()
        kwargs = {}
        effort = _reasoning(name) if own else None
        if effort:
            kwargs["reasoning_effort"] = effort
        response = client.chat.completions.create(
            model=name, max_tokens=max_tokens, temperature=0.2,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + data}}]}],
            **kwargs)
        usage = getattr(response, "usage", None)
        if usage is not None:
            _record(getattr(usage, "total_tokens", 0))
        return _strip_thinking(response.choices[0].message.content or "") if response.choices else ""
    except Exception as e:
        logger.info(f"[AI] vision failed ({name}): {str(e)[:200]}")
        return ""
