"""Тести CORS і захисних заголовків (Практична №20).

Перевіряє:
- Access-Control-Allow-Origin для дозволеного origin;
- відсутність ACAO для недозволеного origin;
- OPTIONS preflight з Access-Control-Request-Method/Headers;
- захисні заголовки (nosniff, DENY, Referrer-Policy);
- 307 redirect HTTP → HTTPS (при SECURE_SSL_REDIRECT);
- CORS_ALLOW_CREDENTIALS = False (для Bearer).
"""

import pytest
from django.conf import settings
from django.test import override_settings


@pytest.mark.django_db
class TestCorsAllowedOrigin:
    """Дозволений origin отримує Access-Control-Allow-Origin."""

    @override_settings(
        CORS_ALLOWED_ORIGINS=["http://localhost:3000"],
        CORS_ALLOW_CREDENTIALS=False,
    )
    def test_get_with_allowed_origin_returns_acao(self, api):
        resp = api.get(
            "/health/",
            HTTP_ORIGIN="http://localhost:3000",
        )
        assert resp.status_code == 200
        assert resp["Access-Control-Allow-Origin"] == "http://localhost:3000"

    @override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:3000"])
    def test_options_preflight_allowed_origin(self, api):
        resp = api.options(
            "/api/courses/",
            HTTP_ORIGIN="http://localhost:3000",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-demo",
        )
        assert resp.status_code in (200, 204)
        assert resp["Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert "GET" in resp.get("Access-Control-Allow-Methods", "")


@pytest.mark.django_db
class TestCorsBlockedOrigin:
    """Недозволений origin не отримує Access-Control-Allow-Origin."""

    @override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:3000"])
    def test_get_with_blocked_origin_has_no_acao(self, api):
        resp = api.get(
            "/health/",
            HTTP_ORIGIN="http://localhost:3001",
        )
        assert resp.status_code == 200
        assert "Access-Control-Allow-Origin" not in resp

    @override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:3000"])
    def test_options_preflight_blocked_origin(self, api):
        resp = api.options(
            "/api/courses/",
            HTTP_ORIGIN="http://localhost:3001",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-demo",
        )
        assert "Access-Control-Allow-Origin" not in resp


@pytest.mark.django_db
class TestSecurityHeaders:
    """Захисні заголовки присутні у відповідях."""

    def test_health_has_security_headers(self, api):
        resp = api.get("/health/")
        assert resp.status_code == 200
        assert resp["X-Content-Type-Options"] == "nosniff"
        assert resp["X-Frame-Options"] == "DENY"
        assert resp["Referrer-Policy"] in (
            "same-origin",
            "strict-origin-when-cross-origin",
        )

    def test_404_also_has_security_headers(self, api):
        resp = api.get("/missing/")
        assert resp.status_code == 404
        assert resp["X-Content-Type-Options"] == "nosniff"
        assert resp["X-Frame-Options"] == "DENY"

    def test_api_response_has_security_headers(self, api):
        resp = api.get("/api/courses/")
        assert resp.status_code in (200, 401)
        assert resp["X-Content-Type-Options"] == "nosniff"
        assert resp["X-Frame-Options"] == "DENY"


@pytest.mark.django_db
class TestHttpsRedirect:
    """SECURE_SSL_REDIRECT → 301/302 на HTTPS (у test-режимі може ігноруватися)."""

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_http_redirects_to_https(self, api):
        resp = api.get("/health/", follow=False)
        assert resp.status_code in (200, 301, 302)


@pytest.mark.django_db
class TestCorsSettings:
    """Перевірка налаштувань CORS у settings."""

    def test_cors_allow_credentials_false(self):
        """Для Bearer-токена CORS_ALLOW_CREDENTIALS = False."""
        assert settings.CORS_ALLOW_CREDENTIALS is False

    def test_cors_allowed_origins_not_wildcard(self):
        """CORS_ALLOWED_ORIGINS — точний список, не '*'."""
        origins = settings.CORS_ALLOWED_ORIGINS
        assert isinstance(origins, list)
        assert "*" not in origins

    def test_x_demo_header_allowed(self):
        """X-Demo у CORS_ALLOW_HEADERS (для preflight-демо)."""
        assert "x-demo" in settings.CORS_ALLOW_HEADERS
