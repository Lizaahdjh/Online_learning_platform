import hashlib
import logging
import time
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    success: bool
    text: str | None = None
    error: str | None = None


def _get_llm_config():
    return {
        "provider": getattr(settings, "LLM_PROVIDER", "mock"),
        "model": getattr(settings, "LLM_MODEL", "gemini-3.5-flash-lite"),
        "base_url": getattr(settings, "LLM_BASE_URL", ""),
        "api_key": getattr(settings, "LLM_API_KEY", ""),
        "timeout": getattr(settings, "LLM_TIMEOUT_S", 15),
        "cache_ttl": getattr(settings, "CACHE_TTL_S", 3600),
        "cache_enabled": getattr(settings, "CACHE_ENABLED", True),
    }


def _cache_key(provider: str, model: str, prompt: str) -> str:
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    return f"llm:{provider}:{model}:{prompt_hash}"


def call_llm(prompt: str, max_tokens: int = 500) -> LLMResult:
    config = _get_llm_config()

    if config["cache_enabled"]:
        cache_key = _cache_key(
            config["provider"],
            config["model"],
            prompt,
        )
        cached = cache.get(cache_key)

        if cached is not None:
            logger.info("LLM cache hit for model=%s", config["model"])
            return LLMResult(success=True, text=cached)

    if config["provider"] == "mock":
        return LLMResult(
            success=True,
            text=f"[MOCK] Відповідь на: {prompt[:100]}",
        )

    if config["provider"] == "openai_compat":
        return _call_openai_compat(prompt, max_tokens, config)

    return LLMResult(
        success=False,
        error=f"Unknown provider: {config['provider']}",
    )


def _call_openai_compat(prompt: str, max_tokens: int, config: dict) -> LLMResult:
    if not config["api_key"]:
        return LLMResult(success=False, error="LLM_API_KEY is not set.")

    if not config["base_url"]:
        return LLMResult(success=False, error="LLM_BASE_URL is not set.")

    url = f"{config['base_url'].rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": config["model"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }

    try:
        logger.info(
            "LLM call: model=%s, prompt_len=%d",
            config["model"],
            len(prompt),
        )

        start = time.perf_counter()

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=config["timeout"],
        )

        response.raise_for_status()
        data = response.json()

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return LLMResult(
                success=False,
                error="Invalid response structure.",
            )

        message = choices[0].get("message")
        if not isinstance(message, dict):
            return LLMResult(
                success=False,
                error="Invalid response structure.",
            )

        text = message.get("content")
        if not isinstance(text, str) or not text.strip():
            return LLMResult(
                success=False,
                error="Empty or invalid response content.",
            )

        elapsed = time.perf_counter() - start

        logger.info(
            "LLM response in %.2fs, %d chars",
            elapsed,
            len(text),
        )

        if config["cache_enabled"]:
            cache.set(
                _cache_key(
                    config["provider"],
                    config["model"],
                    prompt,
                ),
                text,
                timeout=config["cache_ttl"],
            )

        return LLMResult(success=True, text=text)

    except requests.Timeout:
        logger.warning(
            "LLM timeout (%ss) for model=%s",
            config["timeout"],
            config["model"],
        )
        return LLMResult(success=False, error="Timeout")

    except requests.RequestException as exc:
        logger.warning("LLM request failed: %s", exc)
        return LLMResult(success=False, error="LLM request failed.")

    except ValueError:
        logger.warning("LLM returned invalid JSON.")
        return LLMResult(success=False, error="Invalid JSON from LLM.")
