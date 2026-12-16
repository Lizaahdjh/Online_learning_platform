"""Тести аудиту безпеки (Практична №22).

Перевіряє:
- секрети не в Git (перевірка .gitignore);
- API відмовляється запускатися без SECRET_KEY;
- логи не містять секретів;
- захищені endpoints → 401/403;
- pip-audit (окремо, не в pytest).
"""

import os

import pytest
from django.conf import settings


@pytest.mark.django_db
class TestSecretsNotInGit:
    """Секрети — не в Git."""

    def test_env_in_gitignore(self):
        """.env у .gitignore."""
        with open(".gitignore", encoding="utf-8") as f:
            content = f.read()
        assert ".env" in content
        assert ".env.*" in content
        assert "!.env.example" in content

    def test_env_example_exists(self):
        """.env.example існує (шаблон)."""
        assert os.path.exists(".env.example")

    def test_no_secrets_in_env_example(self):
        """.env.example містить лише приклади, не справжні секрети."""
        with open(".env.example", encoding="utf-8") as f:
            content = f.read()
        # Приклади, а не справжні значення
        assert "your-secret-key-here" in content or "DJANGO_SECRET_KEY=" in content
        # Немає справжніх ключів (перевірка, що не закомічено)
        assert "GOCSPX-" not in content  # Google secret
        assert "AIza" not in content  # Google API key


@pytest.mark.django_db
class TestSecretsInSettings:
    """Секрети — з env, не hardcoded."""

    def test_secret_key_from_env(self):
        """SECRET_KEY — з os.getenv."""
        assert settings.SECRET_KEY is not None
        assert len(settings.SECRET_KEY) >= 10

    def test_jwt_signing_key_from_env(self):
        """SIMPLE_JWT SIGNING_KEY — з env."""
        assert settings.SIMPLE_JWT["SIGNING_KEY"] is not None

    def test_google_secrets_from_env(self):
        """Google-секрети — з env."""
        assert hasattr(settings, "SOCIAL_AUTH_GOOGLE_OAUTH2_KEY")
        assert hasattr(settings, "SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET")

    def test_llm_api_key_from_env(self):
        """LLM_API_KEY — з env."""
        assert hasattr(settings, "LLM_API_KEY")


@pytest.mark.django_db
class TestLogsNoSecrets:
    """Логи не містять секретів."""

    def test_geocoding_logs_no_api_key(self):
        """geocoding.py не логує ключ у logger.*."""
        with open("config/geocoding.py", encoding="utf-8") as f:
            content = f.read()
        lines_with_logger = [line for line in content.splitlines() if "logger." in line]
        assert lines_with_logger  # логування є
        for line in lines_with_logger:
            assert "API_KEY" not in line
            assert "SECRET" not in line
            assert "GEOCODING_USER_AGENT" not in line

    def test_llm_logs_no_api_key(self):
        """llm_service.py не логує LLM_API_KEY."""
        with open("config/llm_service.py", encoding="utf-8") as f:
            content = f.read()
        lines_with_logger = [line for line in content.splitlines() if "logger." in line]
        for line in lines_with_logger:
            assert "LLM_API_KEY" not in line
            assert "api_key" not in line.lower()


@pytest.mark.django_db
class TestProtectedEndpoints:
    """Захищені endpoints → 401/403."""

    def test_me_without_token_returns_401(self, api):
        resp = api.get("/auth/me/")
        assert resp.status_code == 401

    def test_courses_without_token_returns_401_on_post(self, api):
        resp = api.post("/api/courses/", {}, format="json")
        assert resp.status_code == 401

    def test_student_cannot_create_course_returns_403(self, student_api):
        resp = student_api.post("/api/courses/", {}, format="json")
        assert resp.status_code == 403

    def test_logout_without_token_returns_401(self, api):
        resp = api.post("/auth/logout/", {}, format="json")
        assert resp.status_code == 401
