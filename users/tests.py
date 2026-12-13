import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from users.services import AuthService


@pytest.mark.django_db
class TestAuth:
    @pytest.fixture
    def client(self):
        return APIClient()

    def test_register_success(self, client):
        payload = {
            "email": "STUDENT14@example.com",
            "password": "DemoPassword14",
            "firstName": " Оксана ",
            "lastName": " Коваль ",
        }
        response = client.post(reverse("auth-register"), payload, format="json")
        assert response.status_code == 201
        assert response.data["email"] == "student14@example.com"
        assert response.data["first_name"] == "Оксана"
        assert response.data["last_name"] == "Коваль"
        assert response.data["roles"] == ["student"]
        assert "password" not in response.data

    def test_register_duplicate_returns_409(self, client):
        payload = {
            "email": "dup@example.com",
            "password": "DemoPassword14",
            "firstName": "A",
            "lastName": "B",
        }
        client.post(reverse("auth-register"), payload, format="json")
        response = client.post(reverse("auth-register"), payload, format="json")
        assert response.status_code == 409

    def test_register_weak_password_returns_400(self, client):
        payload = {
            "email": "weak@example.com",
            "password": "short",
            "firstName": "A",
            "lastName": "B",
        }
        response = client.post(reverse("auth-register"), payload, format="json")
        assert response.status_code == 400

    def test_login_success(self, client):
        AuthService.register(
            {
                "email": "login@example.com",
                "password": "DemoPassword14",
                "first_name": "Login",
                "last_name": "Test",
            }
        )

        response = client.post(
            reverse("auth-login"),
            {"email": "login@example.com", "password": "DemoPassword14"},
            format="json",
        )

        assert response.status_code == 200
        assert response.data["user"]["email"] == "login@example.com"
        assert response.data["user"]["first_name"] == "Login"
        assert response.data["user"]["last_name"] == "Test"
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_wrong_password_returns_401(self, client):
        AuthService.register(
            {
                "email": "wrong@example.com",
                "password": "DemoPassword14",
                "first_name": "Wrong",
                "last_name": "Test",
            }
        )
        response = client.post(
            reverse("auth-login"),
            {"email": "wrong@example.com", "password": "WrongPassword14"},
            format="json",
        )
        assert response.status_code == 401
        assert response.data["detail"] == "Invalid email or password."

    def test_login_unknown_email_returns_401(self, client):
        response = client.post(
            reverse("auth-login"),
            {"email": "unknown@example.com", "password": "DemoPassword14"},
            format="json",
        )
        assert response.status_code == 401
