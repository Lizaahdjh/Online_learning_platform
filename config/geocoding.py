import logging
from dataclasses import dataclass

import requests
from django.core.cache import cache

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Coordinates:
    latitude: float
    longitude: float


def _normalize_address(address: str) -> str:
    return " ".join(address.strip().lower().split())


def _cache_key(address: str) -> str:
    # Транслітерація кирилиці для безпечного ключа кешу
    normalized = _normalize_address(address)
    safe = normalized.encode("ascii", "ignore").decode("ascii")
    if not safe:
        # Якщо після транслітерації нічого не залишилося — використовуємо hash
        import hashlib

        safe = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"geocoding:{safe}"


def geocode_address(address: str) -> Coordinates | None:
    """
    Геокодує адресу через Nominatim (OpenStreetMap).
    Без API-ключа. Обмеження: 1 запит/сек, User-Agent обов'язковий.
    """
    if not address or not address.strip():
        return None

    key = _cache_key(address)
    cached = cache.get(key)
    if cached is not None:
        return None if cached == "__not_found__" else cached

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": address, "format": "json", "limit": 1}
    headers = {
        "User-Agent": "OnlineLearningPlatform/1.0 (https://github.com/Lizaahdjh/Online_learning_platform)"
    }

    try:
        logger.info("Geocoding: %s", address)
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        if not data:
            cache.set(key, "__not_found__", timeout=600)  # 10 хв
            return None
        first = data[0]
        coords = Coordinates(
            latitude=float(first["lat"]),
            longitude=float(first["lon"]),
        )
        cache.set(key, coords, timeout=3600)  # 60 хв
        return coords
    except requests.Timeout:
        logger.warning("Nominatim timeout for: %s", address)
        return None
    except requests.RequestException as exc:
        logger.warning("Nominatim failed for %s: %s", address, exc)
        return None
