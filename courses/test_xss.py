import pytest
from django.test import Client

from courses.models import Category, Course
from users.models import User


@pytest.fixture
def course_with_script(db):
    teacher = User.objects.create_user(
        username="xss_teacher", password="pass12345", role="teacher"
    )
    category = Category.objects.create(name="XSS", slug="xss")
    return Course.objects.create(
        title="XSS course",
        slug="xss-course",
        description="<script>alert('xss')</script> C# & .NET: 2 < 3",
        category=category,
        teacher=teacher,
        level="beginner",
        price=0,
        duration_hours=1,
        status="draft",
    )


def test_unsafe_card_contains_raw_script(course_with_script):
    client = Client()
    resp = client.get(f"/xss-demo/unsafe/{course_with_script.id}/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "<script>alert('xss')</script>" in body
    assert resp["Content-Type"].startswith("text/html")


def test_safe_card_escapes_script(course_with_script):
    client = Client()
    resp = client.get(f"/xss-demo/safe/{course_with_script.id}/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "<script>alert('xss')</script>" not in body
    assert "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;" in body
    assert "C# &amp; .NET: 2 &lt; 3" in body


def test_safe_card_sets_csp_header(course_with_script):
    client = Client()
    resp = client.get(f"/xss-demo/safe/{course_with_script.id}/")
    assert resp["Content-Security-Policy"] == "default-src 'self'"


def test_missing_course_returns_404(db):
    client = Client()
    assert client.get("/xss-demo/unsafe/999999/").status_code == 404
    assert client.get("/xss-demo/safe/999999/").status_code == 404


def test_db_description_not_encoded(course_with_script):
    """Кодування змінює HTML-відповідь, а не значення в БД."""
    course_with_script.refresh_from_db()
    assert "<script>alert('xss')</script>" in course_with_script.description
