import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, identify_hasher
from django.urls import reverse
from rest_framework.test import APIClient

from users.services import AuthService

User = get_user_model()


@pytest.mark.django_db
class TestAuth:
    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def user(self):
        return AuthService.register(
            {
                "email": "test@example.com",
                "password": "DemoPassword14",
                "first_name": "Test",
                "last_name": "User",
            }
        )

    def get_tokens(self, client):
        response = client.post(
            reverse("auth-login"),
            {
                "email": "test@example.com",
                "password": "DemoPassword14",
            },
            format="json",
        )
        assert response.status_code == 200
        return response.data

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

    def test_password_is_stored_as_bcrypt_hash(self, user):
        user.refresh_from_db()
        assert user.password != "DemoPassword14"
        assert identify_hasher(user.password).algorithm == "bcrypt"
        assert check_password("DemoPassword14", user.password)
        assert not check_password("WrongPassword14", user.password)

    def test_login_success(self, client, user):
        response = client.post(
            reverse("auth-login"),
            {
                "email": "test@example.com",
                "password": "DemoPassword14",
            },
            format="json",
        )
        assert response.status_code == 200
        assert response.data["user"]["email"] == "test@example.com"
        assert response.data["user"]["first_name"] == "Test"
        assert response.data["user"]["last_name"] == "User"
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_wrong_password_returns_401(self, client, user):
        response = client.post(
            reverse("auth-login"),
            {
                "email": "test@example.com",
                "password": "WrongPassword14",
            },
            format="json",
        )
        assert response.status_code == 401
        assert response.data["detail"] == "Invalid email or password."

    def test_login_unknown_email_returns_401(self, client):
        response = client.post(
            reverse("auth-login"),
            {
                "email": "unknown@example.com",
                "password": "DemoPassword14",
            },
            format="json",
        )
        assert response.status_code == 401

    def test_me_without_token_returns_401(self, client):
        response = client.get(reverse("auth-me"))
        assert response.status_code == 401

    def test_me_with_valid_access_token_returns_200(self, client, user):
        tokens = self.get_tokens(client)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = client.get(reverse("auth-me"))
        assert response.status_code == 200
        assert response.data["email"] == user.email

    def test_me_with_invalid_access_token_returns_401(self, client):
        client.credentials(HTTP_AUTHORIZATION="Bearer invalid.access.token")
        response = client.get(reverse("auth-me"))
        assert response.status_code == 401

    def test_refresh_returns_new_tokens(self, client, user):
        tokens = self.get_tokens(client)
        response = client.post(
            reverse("auth-refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data

    def test_logout_blacklists_refresh_token(self, client, user):
        tokens = self.get_tokens(client)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        logout_response = client.post(
            reverse("auth-logout"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert logout_response.status_code == 205

        refresh_response = client.post(
            reverse("auth-refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert refresh_response.status_code == 401
