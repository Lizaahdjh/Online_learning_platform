import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from users.models import User

from .models import Category, Course


@pytest.mark.django_db
class TestCourseNPlusOne:
    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def data(self):
        teacher = User.objects.create_user(
            username="teacher1", password="pass", role=User.Role.TEACHER
        )
        cat = Category.objects.create(name="Backend")
        for i in range(5):
            Course.objects.create(
                title=f"Course {i}",
                description="desc",
                category=cat,
                teacher=teacher,
                price=(i + 1) * 10,
            )
        return {"teacher": teacher, "category": cat}

    def test_course_list_num_queries(self, client, data, django_assert_num_queries):
        with django_assert_num_queries(2):
            response = client.get(reverse("course-list"))
        assert response.status_code == 200
        assert response.data["count"] == 5

    def test_course_list_deterministic_ordering(self, client, data):
        response = client.get(reverse("course-list") + "?ordering=-price")
        assert response.status_code == 200
        results = response.data["results"]
        prices = [float(c["price"]) for c in results]
        assert prices == sorted(prices, reverse=True)


@pytest.mark.django_db
class TestValidation:
    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def data(self):
        teacher = User.objects.create_user(
            username="teacher2", password="pass", role=User.Role.TEACHER
        )
        cat = Category.objects.create(name="Frontend")
        return {"teacher": teacher, "category": cat}

    def test_create_course_empty_title_returns_400(self, client, data):
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "beginner",
            "price": "0.00",
            "duration_hours": 0,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        # Перевіряємо RFC 7807
        assert response.data["type"] == "about:blank"
        assert response.data["title"] == "Помилка валідації"
        assert "invalid_params" in response.data
        assert any(p["name"] == "title" for p in response.data["invalid_params"])

    def test_create_course_negative_price_returns_400(self, client, data):
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "Valid Title",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "beginner",
            "price": "-10.00",
            "duration_hours": 10,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        assert any(p["name"] == "price" for p in response.data["invalid_params"])

    def test_create_advanced_course_free_returns_400(self, client, data):
        """Бізнес-правило: advanced-курс не може бути безкоштовним."""
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "Advanced Course",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "advanced",
            "price": "0.00",
            "duration_hours": 10,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        assert any(p["name"] == "price" for p in response.data["invalid_params"])

    def test_course_not_found_returns_404(self, client):
        response = client.get(reverse("course-detail", args=[99999]))
        assert response.status_code == 404
        assert response.data["title"] == "Ресурс не знайдено"

    def test_response_has_trace_id(self, client, data):
        response = client.get(reverse("course-detail", args=[99999]))
        assert "traceId" in response.data
