import pytest
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
class TestCsrfDemo:
    def test_form_view_sets_csrf_cookie(self):
        client = Client()
        resp = client.get(reverse("csrf_demo:form"))
        assert resp.status_code == 200
        assert "csrftoken" in resp.cookies
        assert b"csrfmiddlewaretoken" in resp.content

    def test_unsafe_register_without_csrf_succeeds(self):
        """Вразливий обробник: POST без CSRF-токена проходить."""
        client = Client()
        client.get(reverse("csrf_demo:form"))  # логін + cookie
        resp = client.post(reverse("csrf_demo:unsafe-register"))
        assert resp.status_code == 200
        assert b"UNSAFE: registration created" in resp.content

    def test_safe_register_without_csrf_returns_403(self):
        """Захищений обробник: POST без CSRF-токена → 403."""
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("csrf_demo:form"))  # логін + cookie, але без токена в POST
        resp = client.post(reverse("csrf_demo:safe-register"))
        assert resp.status_code == 403

    def test_safe_register_with_csrf_succeeds(self):
        """Захищений обробник: POST з CSRF-токеном → 200."""
        client = Client(enforce_csrf_checks=True)
        resp_get = client.get(reverse("csrf_demo:form"))
        csrf = resp_get.cookies["csrftoken"].value
        resp = client.post(
            reverse("csrf_demo:safe-register"),
            {"csrfmiddlewaretoken": csrf},
        )
        assert resp.status_code == 200
        assert b"SAFE: registration created" in resp.content

    def test_attacker_page_contains_both_forms(self):
        client = Client()
        resp = client.get(reverse("csrf_demo:attacker"))
        assert resp.status_code == 200
        assert b"unsafe/register" in resp.content
        assert b"safe/register" in resp.content

    def test_reset_clears_counter(self):
        client = Client()
        client.get(reverse("csrf_demo:form"))
        client.post(reverse("csrf_demo:unsafe-register"))
        client.get(reverse("csrf_demo:reset"))
        resp = client.get(reverse("csrf_demo:form"))
        assert b"<strong>0</strong>" in resp.content
