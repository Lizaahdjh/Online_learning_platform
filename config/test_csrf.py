import pytest
from django.test import Client

from courses.models import Category, Course
from users.models import User


@pytest.fixture
def csrf_teacher(db):
    """Викладач із email (для login через /auth/login/)."""
    return User.objects.create_user(
        username="csrf_teacher",
        email="csrf_teacher@example.com",
        password="pass12345",
        role=User.Role.TEACHER,
    )


@pytest.fixture
def csrf_category(db):
    return Category.objects.create(name="CSRF", slug="csrf")


@pytest.mark.django_db
class TestJwtApiNoCsrf:
    """Pure-JWT API: Bearer у заголовку → CSRF не застосовний."""

    def test_jwt_post_without_csrf_token_succeeds(
        self, api, csrf_teacher, csrf_category
    ):
        """POST з Bearer-токеном без X-CSRFToken проходить."""
        login = api.post(
            "/auth/login/",
            {"email": csrf_teacher.email, "password": "pass12345"},
            format="json",
        )
        assert login.status_code == 200
        access = login.data["access"]
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        resp = api.post(
            "/api/courses/",
            {
                "title": "CSRF-free course",
                "description": "desc",
                "category": csrf_category.id,
                "teacher": csrf_teacher.id,
                "level": "beginner",
                "price": "0.00",
                "duration_hours": 1,
            },
            format="json",
        )
        assert resp.status_code in (201, 400)
        assert resp.status_code != 403

    def test_jwt_patch_without_csrf_token_succeeds(
        self, api, csrf_teacher, csrf_category
    ):
        """PATCH з Bearer-токеном без X-CSRFToken проходить."""
        course = Course.objects.create(
            title="Tmp",
            slug="tmp-csrf",
            description="d",
            category=csrf_category,
            teacher=csrf_teacher,
            level="beginner",
            price=0,
            duration_hours=1,
            status="draft",
        )
        login = api.post(
            "/auth/login/",
            {"email": csrf_teacher.email, "password": "pass12345"},
            format="json",
        )
        assert login.status_code == 200
        access = login.data["access"]
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        resp = api.patch(
            f"/api/courses/{course.id}/",
            {"title": "Updated without CSRF"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.status_code != 403


@pytest.mark.django_db
class TestAdminRequiresCsrf:
    """Django Admin (session + cookie) — CSRF застосовний."""

    @pytest.fixture
    def admin_for_admin_panel(self):
        return User.objects.create_superuser(
            username="admin_panel",
            email="admin_panel@example.com",
            password="pass12345",
        )

    @pytest.fixture
    def csrf_client(self):
        """Client із увімкненою CSRF-перевіркою (за замовчуванням Django її вимикає)."""
        return Client(enforce_csrf_checks=True)

    def test_admin_login_without_csrf_returns_403(self, csrf_client):
        """POST /admin/login/ без CSRF-токена → 403."""
        resp = csrf_client.post(
            "/admin/login/",
            {"username": "admin", "password": "pass"},
        )
        assert resp.status_code == 403
        assert b"CSRF" in resp.content

    def test_admin_login_with_csrf_succeeds(self, csrf_client, admin_for_admin_panel):
        """POST /admin/login/ з CSRF-токеном → 200/302 (не 403)."""
        get_resp = csrf_client.get("/admin/login/")
        assert get_resp.status_code == 200
        csrf = get_resp.cookies["csrftoken"].value
        resp = csrf_client.post(
            "/admin/login/",
            {
                "username": admin_for_admin_panel.username,
                "password": "pass12345",
                "csrfmiddlewaretoken": csrf,
            },
        )
        assert resp.status_code in (200, 302)
        assert resp.status_code != 403

    def test_admin_login_with_wrong_csrf_returns_403(self, csrf_client):
        """POST /admin/login/ з неправильним CSRF-токеном → 403."""
        resp = csrf_client.post(
            "/admin/login/",
            {
                "username": "admin",
                "password": "pass",
                "csrfmiddlewaretoken": "wrong-token",
            },
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestCsrfMiddlewarePresent:
    """CsrfViewMiddleware увімкнено (для Admin), але не впливає на JWT API."""

    def test_csrf_middleware_in_settings(self):
        from django.conf import settings

        assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE

    def test_session_authentication_not_in_drf(self):
        """SessionAuthentication прибрано з DEFAULT_AUTHENTICATION_CLASSES."""
        from django.conf import settings

        auth_classes = settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
        assert "rest_framework.authentication.SessionAuthentication" not in auth_classes
        assert (
            "rest_framework_simplejwt.authentication.JWTAuthentication" in auth_classes
        )
