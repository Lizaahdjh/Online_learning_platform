import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


def generate_lesson_description(title: str, topic: str) -> str | None:
    """
    Генерує опис уроку через Gemini API.
    Кешує результат на 24 години.
    """
    cache_key = f"ai:lesson:{title}:{topic}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    api_key = getattr(settings, "GEMINI_API_KEY", "")
    if not api_key:
        logger.warning("GEMINI_API_KEY is not set.")
        return None

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/gemini-pro:generateContent?key={api_key}"
    )
    prompt = (
        f"Напиши короткий опис (2-3 речення) для уроку '{title}' "
        f"на тему '{topic}'. Мова: українська."
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        logger.info("Gemini: generating description for '%s'", title)
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        cache.set(cache_key, text, timeout=86400)  # 24 години
        return text
    except requests.Timeout:
        logger.warning("Gemini timeout for '%s'", title)
        return None
    except (requests.RequestException, KeyError) as exc:
        logger.warning("Gemini failed for '%s': %s", title, exc)
        return None
