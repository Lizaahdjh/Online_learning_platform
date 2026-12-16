import os
import shutil
import tempfile

import pytest
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient

from courses.models import Category, Course
from users.models import User

os.environ.setdefault("DJANGO_ENV", "development")
os.environ["ENABLE_HTTPS_REDIRECT"] = "0"


@pytest.fixture(autouse=True)
def use_temp_media_root():
    """
    Тимчасово змінює MEDIA_ROOT на час тестів, щоб не засмічувати робочу папку media/.
    Файли, завантажені під час тестів, зберігаються в тимчасовій папці,
    яка автоматично видаляється після завершення тесту.
    """
    temp_dir = tempfile.mkdtemp()
    with override_settings(MEDIA_ROOT=temp_dir):
        yield
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(autouse=True)
def clear_cache():
    """Очищає кеш перед кожним тестом (щоб уникнути впливу між тестами)."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api():
    """Анонімний API-клієнт."""
    return APIClient()


@pytest.fixture
def teacher(db):
    """Викладач."""
    return User.objects.create_user(
        username="teacher",
        email="teacher@example.com",
        password="pass",
        role=User.Role.TEACHER,
    )


@pytest.fixture
def student(db):
    """Студент."""
    return User.objects.create_user(
        username="student",
        email="student@example.com",
        password="pass",
        role=User.Role.STUDENT,
    )


@pytest.fixture
def admin_user(db):
    """Адміністратор."""
    return User.objects.create_user(
        username="admin",
        email="admin@example.com",
        password="pass",
        role=User.Role.ADMIN,
    )


@pytest.fixture
def student_api(student):
    """API-клієнт, автентифікований як студент."""
    client = APIClient()
    client.force_authenticate(user=student)
    return client


@pytest.fixture
def admin_api(admin_user):
    """API-клієнт, автентифікований як адміністратор."""
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def category(db):
    """Категорія курсів."""
    return Category.objects.create(name="Backend")


@pytest.fixture
def make_course(db, teacher, category):
    """Фабрика курсів: make_course(title="X", price=100, ...)."""

    def _make_course(**overrides):
        data = {
            "title": "Course",
            "description": "desc",
            "category": category,
            "teacher": teacher,
            "level": "beginner",
            "price": 10,
            "duration_hours": 5,
        }
        data.update(overrides)
        return Course.objects.create(**data)

    return _make_course
