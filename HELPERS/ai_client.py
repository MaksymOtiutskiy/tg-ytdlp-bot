"""
Thin client for the AI buddy: any OpenAI-compatible chat API or the Anthropic API.

Nothing is chosen by default - the owner sets:
  AI_PROVIDER   openai | anthropic   ("openai" = any OpenAI-compatible API: OpenAI, NVIDIA,
                                      OpenRouter, Groq, Together, a local Ollama/LM Studio, ...)
  AI_API_KEY    the key for that provider
  AI_MODEL      model id as the provider spells it
  AI_BASE_URL   optional; e.g. https://integrate.api.nvidia.com/v1, https://openrouter.ai/api/v1
"""

import functools
import json
import os
import re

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
    from openai import OpenAI
    kwargs = {"api_key": _api_key() or "none", "timeout": 60.0, "max_retries": 2}
    if _cfg("AI_BASE_URL"):
        kwargs["base_url"] = _cfg("AI_BASE_URL")
    return OpenAI(**kwargs)


@functools.lru_cache(maxsize=1)
def _anthropic():
    import anthropic
    kwargs = {"api_key": _api_key(), "timeout": 60.0, "max_retries": 2}
    if _cfg("AI_BASE_URL"):
        kwargs["base_url"] = _cfg("AI_BASE_URL")
    return anthropic.Anthropic(**kwargs)


_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _strip_thinking(text: str) -> str:
    text = _THINK_RE.sub("", text or "")
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.strip()


def complete(system: str, messages: list) -> str:
    """
    One reply for a conversation. `messages` is a list of {"role": "user"|"assistant", "content": str}.
    Returns '' on any error (the bot then just stays silent).
    """
    if not configured():
        return ""
    max_tokens = int(_cfg("AI_MAX_TOKENS", 2000) or 2000)
    try:
        if provider() == "anthropic":
            return _strip_thinking(_complete_anthropic(system, messages, max_tokens))
        return _strip_thinking(_complete_openai(system, messages, max_tokens))
    except Exception as e:  # provider-specific errors are logged inside
        logger.error(f"[AI] Request failed: {e}")
        return ""


def _complete_openai(system, messages, max_tokens) -> str:
    import openai
    kwargs = {}
    extra = _cfg("AI_EXTRA_BODY")
    if extra:
        try:
            kwargs["extra_body"] = json.loads(extra) if isinstance(extra, str) else extra
        except ValueError:
            logger.warning("[AI] AI_EXTRA_BODY is not valid JSON, ignored")
    try:
        response = _openai().chat.completions.create(
            model=model(),
            messages=[{"role": "system", "content": system}] + messages,
            max_tokens=max_tokens,
            temperature=float(_cfg("AI_TEMPERATURE", 0.9)),
            **kwargs,
        )
    except openai.AuthenticationError:
        logger.error("[AI] Invalid AI_API_KEY")
        return ""
    except openai.RateLimitError:
        logger.warning("[AI] Rate limited by the API")
        return ""
    except openai.APIStatusError as e:
        logger.error(f"[AI] API error {e.status_code}: {e.message}")
        return ""
    except openai.APIConnectionError as e:
        logger.error(f"[AI] Connection error: {e}")
        return ""
    if not response.choices:
        return ""
    return response.choices[0].message.content or ""


def _complete_anthropic(system, messages, max_tokens) -> str:
    import anthropic
    kwargs = {}
    effort = _cfg("AI_EFFORT")
    if effort:
        kwargs["output_config"] = {"effort": effort}
    try:
        response = _anthropic().messages.create(
            model=model(),
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            **kwargs,
        )
    except anthropic.AuthenticationError:
        logger.error("[AI] Invalid AI_API_KEY")
        return ""
    except anthropic.RateLimitError:
        logger.warning("[AI] Rate limited by the API")
        return ""
    except anthropic.APIStatusError as e:
        logger.error(f"[AI] API error {e.status_code}: {e.message}")
        return ""
    except anthropic.APIConnectionError as e:
        logger.error(f"[AI] Connection error: {e}")
        return ""
    if response.stop_reason == "refusal":
        logger.info("[AI] Model declined to answer")
        return ""
    return "".join(block.text for block in response.content if block.type == "text")
