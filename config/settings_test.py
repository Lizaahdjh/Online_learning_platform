"""Налаштування для pytest: вимикаємо HTTPS-redirect і secure-cookie.

Тести працюють по HTTP, тому SECURE_SSL_REDIRECT має бути False.
"""

from .settings import *  # noqa: F401, F403

# --- Вимикаємо HTTPS-перенаправлення для тестів ---
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

# --- DEBUG для тестів (щоб працювали деякі перевірки) ---
DEBUG = True

# --- Дозволяємо testserver ---
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]

# --- Google OAuth: тестові ключі (не справжні) ---
SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = "test-key"
SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = "test-secret"

# --- Прибираємо зайві обмеження ---
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://testserver",
]
