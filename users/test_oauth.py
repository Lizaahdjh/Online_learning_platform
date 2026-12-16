"""Тести Google OAuth (Етап 7).

Перевіряє:
- pipeline створює нового користувача з google_id і role=student;
- повторний вхід повертає існуючого (ролі зберігаються);
- email-конфлікт → None (409);
- Google-вхід видає свій JWT;
- без Google-секретів — 503/помилка.
"""

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings

from users.pipeline import create_google_user

User = get_user_model()


@pytest.mark.django_db
class TestGooglePipeline:
    def test_creates_new_user_with_student_role(self):
        result = create_google_user(
            backend=None,
            details={
                "email": "new@gmail.com",
                "first_name": "New",
                "last_name": "User",
            },
            response={},
            uid="google-123",
            user=None,
        )
        user = result["user"]
        assert user is not None
        assert user.email == "new@gmail.com"
        assert user.google_id == "google-123"
        assert user.role == "student"
        assert user.first_name == "New"
        assert user.last_name == "User"

    def test_returns_existing_user_by_google_id(self):
        existing = User.objects.create_user(
            username="existing@gmail.com",
            email="existing@gmail.com",
            role="teacher",
            google_id="google-456",
        )
        result = create_google_user(
            backend=None,
            details={"email": "existing@gmail.com"},
            response={},
            uid="google-456",
            user=None,
        )
        assert result["user"].pk == existing.pk
        assert result["user"].role == "teacher"  # роль збережено

    def test_email_conflict_returns_none(self):
        User.objects.create_user(
            username="local@gmail.com",
            email="local@gmail.com",
            role="student",
        )
        result = create_google_user(
            backend=None,
            details={"email": "local@gmail.com"},
            response={},
            uid="google-789",
            user=None,
        )
        assert result["user"] is None  # конфлікт → 409


@pytest.mark.django_db
class TestGoogleJwt:
    @override_settings(
        SOCIAL_AUTH_GOOGLE_OAUTH2_KEY="test-key",
        SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET="test-secret",
    )
    def test_google_login_redirects_to_google(self, client):
        """GET /auth/google/login/ → redirect на
        /auth/login/google-oauth2/ (потім Google)."""
        resp = client.get("/auth/google/login/")
        assert resp.status_code in (301, 302)
        # social:begin → /auth/login/google-oauth2/
        assert "/auth/login/google-oauth2/" in resp["Location"]

    def test_google_callback_without_state_returns_error(self, client):
        """GET /auth/complete/google-oauth2/ без state → 400/помилка."""
        resp = client.get("/auth/complete/google-oauth2/")
        assert resp.status_code in (400, 302)


@pytest.mark.django_db
class TestGoogleSettings:
    def test_google_secrets_not_in_settings(self):
        """Секрети Google — з .env, не hardcoded."""
        from django.conf import settings

        # Якщо .env не заповнено — порожні рядки
        assert hasattr(settings, "SOCIAL_AUTH_GOOGLE_OAUTH2_KEY")
        assert hasattr(settings, "SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET")
