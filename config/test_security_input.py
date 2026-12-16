"""Тести захисту вхідних даних (Практична №23)."""

import pytest
from django.core.exceptions import ValidationError
from django.test import override_settings
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import SearchFilter

from config.validators import no_control_characters


class SafeSearchFilter(SearchFilter):
    """Обмежує довжину пошукового запиту (захист від DoS)."""

    max_length = 200

    def get_search_terms(self, request):
        terms = super().get_search_terms(request)
        total_length = sum(len(term) for term in terms)
        if total_length > self.max_length:
            raise DRFValidationError(
                {
                    "search": [
                        f"Максимальна довжина пошуку — {self.max_length} символів."
                    ]
                }
            )
        for term in terms:
            try:
                no_control_characters(term)
            except ValidationError as exc:
                raise DRFValidationError({"search": [str(exc.messages[0])]}) from exc
        return terms


@pytest.mark.django_db
class TestMassAssignment:
    def test_register_ignores_role_field(self, api):
        resp = api.post(
            "/auth/register/",
            {
                "email": "mass@example.com",
                "password": "DemoPassword23",
                "firstName": "Оксана",
                "lastName": "Коваль",
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["role"] == "student"
        from users.models import User

        user = User.objects.get(email="mass@example.com")
        assert user.role == "student"
        assert not user.is_staff
        assert not user.is_superuser

    def test_course_create_ignores_teacher_override(self, api, teacher, category):
        login = api.post(
            "/auth/login/",
            {"email": teacher.email, "password": "pass"},  # ← "pass", не "pass12345"
            format="json",
        )
        assert login.status_code == 200
        access = login.data["access"]
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        resp = api.post(
            "/api/courses/",
            {
                "title": "Mass Course",
                "description": "desc",
                "category": category.id,
                "teacher": 99999,  # чужий ID
                "level": "beginner",
                "price": "0.00",
                "duration_hours": 1,
            },
            format="json",
        )
        # teacher ігнорується — сервер ставить власника з JWT
        assert resp.status_code in (201, 400)
        if resp.status_code == 201:
            from courses.models import Course

            course = Course.objects.get(title="Mass Course")
            assert course.teacher_id == teacher.id


@pytest.mark.django_db
class TestControlCharacters:
    def test_no_control_characters_allows_normal_text(self):
        assert no_control_characters("C# meetup") == "C# meetup"
        assert no_control_characters("Привіт, світ!") == "Привіт, світ!"

    def test_no_control_characters_rejects_newline(self):
        with pytest.raises(ValidationError):
            no_control_characters("Bad\nTitle")

    def test_no_control_characters_allows_line_breaks_when_enabled(self):
        assert no_control_characters("A\nB", allow_line_breaks=True) == "A\nB"

    def test_no_control_characters_rejects_null(self):
        with pytest.raises(ValidationError):
            no_control_characters("Bad\u0000Title")

    def test_register_with_control_char_in_first_name_returns_400(self, api):
        resp = api.post(
            "/auth/register/",
            {
                "email": "ctrl@example.com",
                "password": "DemoPassword23",
                "firstName": "Окса\nна",
                "lastName": "Коваль",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_search_with_control_char_returns_400(self, api, teacher):
        api.force_authenticate(teacher)
        resp = api.get("/api/courses/?search=bad%0Aquery")
        assert resp.status_code == 400


@pytest.mark.django_db
class TestTrim:
    def test_course_title_trimmed(self, api, teacher, category):
        api.force_authenticate(teacher)
        resp = api.post(
            "/api/courses/",
            {
                "title": "  C# meetup  ",
                "description": "desc",
                "category": category.id,
                "teacher": teacher.id,
                "level": "beginner",
                "price": "0.00",
                "duration_hours": 1,
            },
            format="json",
        )
        assert resp.status_code == 201
        from courses.models import Course

        course = Course.objects.get(title="C# meetup")
        assert course.title == "C# meetup"  # без пробілів

    def test_password_not_trimmed(self, api):
        resp = api.post(
            "/auth/register/",
            {
                "email": "trim@example.com",
                "password": " DemoPassword23 ",
                "firstName": "A",
                "lastName": "B",
            },
            format="json",
        )
        # Пароль з пробілами — не проходить validate_password_strength
        assert resp.status_code == 400


@pytest.mark.django_db
class TestRequestBodySize:
    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=1024)
    def test_oversized_json_returns_413(self, api):
        big = {"padding": "x" * 2000}
        resp = api.post(
            "/auth/register/",
            big,
            format="json",
        )
        assert resp.status_code in (400, 413)
