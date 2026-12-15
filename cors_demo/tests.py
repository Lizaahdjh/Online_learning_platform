import pytest
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
class TestCorsDemo:
    def test_cors_page_returns_html(self):
        """GET /cors-demo/ — HTML-сторінка з кнопками."""
        client = Client()
        resp = client.get(reverse("cors_demo:page"))
        assert resp.status_code == 200
        assert resp["Content-Type"].startswith("text/html")
        assert b"X-Demo" in resp.content
        assert b"fetch" in resp.content
        assert b"API_BASE" in resp.content

    def test_cors_page_stub_returns_html(self):
        client = Client()
        resp = client.get(reverse("cors_demo:stub"))
        assert resp.status_code == 200
        assert b"CORS Demo" in resp.content
