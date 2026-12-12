import hashlib
import logging
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Coordinates:
    latitude: float
    longitude: float


def _normalize_address(address: str) -> str:
    return " ".join(address.strip().lower().split())


def _cache_key(address: str) -> str:
    normalized = _normalize_address(address)
    safe = normalized.encode("ascii", "ignore").decode("ascii")
    if not safe:
        safe = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"geocoding:{safe}"


def geocode_address(address: str) -> Coordinates | None:
    """Геокодує адресу через Nominatim (OpenStreetMap)."""
    if not address or not address.strip():
        return None

    cache_enabled = getattr(settings, "CACHE_ENABLED", True)
    cache_ttl = getattr(settings, "CACHE_TTL_S", 3600)
    negative_ttl = min(cache_ttl // 6, 600)

    key = _cache_key(address)
    if cache_enabled:
        cached = cache.get(key)
        if cached is not None:
            return None if cached == "__not_found__" else cached

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": address, "format": "json", "limit": 1}
    headers = {
        "User-Agent": getattr(
            settings,
            "GEOCODING_USER_AGENT",
            "OnlineLearningPlatform/1.0 (https://github.com/Lizaahdjh/Online_learning_platform)",
        )
    }

    try:
        logger.info("Geocoding: %s", address)
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        if not data:
            if cache_enabled:
                cache.set(key, "__not_found__", timeout=negative_ttl)
            return None
        first = data[0]
        coords = Coordinates(
            latitude=float(first["lat"]),
            longitude=float(first["lon"]),
        )
        if cache_enabled:
            cache.set(key, coords, timeout=cache_ttl)
        return coords
    except requests.Timeout:
        logger.warning("Nominatim timeout for: %s", address)
        return None
    except requests.RequestException as exc:
        logger.warning("Nominatim failed for %s: %s", address, exc)
        return None
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Nominatim invalid response for %s: %s", address, exc)
        return None
