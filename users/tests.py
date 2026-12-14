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


@pytest.mark.django_db
class TestUserRoleManagement:
    def test_admin_can_grant_and_revoke_teacher_role(self):
        admin = User.objects.create_user(
            username="admin_role",
            email="admin_role@example.com",
            password="pass",
            role=User.Role.ADMIN,
        )
        student = User.objects.create_user(
            username="student_role",
            email="student_role@example.com",
            password="pass",
            role=User.Role.STUDENT,
        )
        client = APIClient()
        client.force_authenticate(user=admin)

        url = reverse("user-role-manage", args=[student.id, "teacher"])
        resp_put = client.put(url)
        assert resp_put.status_code == 204
        student.refresh_from_db()
        assert student.role == User.Role.TEACHER

        resp_del = client.delete(url)
        assert resp_del.status_code == 204
        student.refresh_from_db()
        assert student.role == User.Role.STUDENT

    def test_non_admin_gets_403(self):
        student = User.objects.create_user(
            username="student_only",
            email="student_only@example.com",
            password="pass",
            role=User.Role.STUDENT,
        )
        client = APIClient()
        client.force_authenticate(user=student)

        url = reverse("user-role-manage", args=[student.id, "teacher"])
        assert client.put(url).status_code == 403

    def test_invalid_role_name_returns_400(self):
        admin = User.objects.create_user(
            username="admin_role2",
            email="admin_role2@example.com",
            password="pass",
            role=User.Role.ADMIN,
        )
        client = APIClient()
        client.force_authenticate(user=admin)

        url = reverse("user-role-manage", args=[admin.id, "admin"])
        assert client.put(url).status_code == 400

    def test_unknown_user_returns_404(self):
        admin = User.objects.create_user(
            username="admin_role3",
            email="admin_role3@example.com",
            password="pass",
            role=User.Role.ADMIN,
        )
        client = APIClient()
        client.force_authenticate(user=admin)

        url = reverse("user-role-manage", args=[99999, "teacher"])
        assert client.put(url).status_code == 404
