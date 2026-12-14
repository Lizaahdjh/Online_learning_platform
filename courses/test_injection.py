"""Тести SQL Injection (Практична №18).

Демонструє:
1. Вразливий raw-SQL зі склеюванням -> OR '1'='1' повертає всі рядки.
2. Параметризований raw-SQL -> пейлоад трактується як одне значення.
3. ORM (icontains) -> пейлоад не змінює структуру запиту.
"""

import pytest
from django.db import connection
from rest_framework.test import APIClient

from courses.models import Category, Course
from users.models import User


@pytest.fixture
def category(db):
    return Category.objects.create(name="Sec", slug="sec")


@pytest.fixture
def teacher(db):
    return User.objects.create_user(
        username="sec_teacher", password="pass12345", role="teacher"
    )


@pytest.fixture
def two_courses(db, teacher, category):
    c1 = Course.objects.create(
        title="First meetup",
        slug="first-meetup",
        description="d",
        category=category,
        teacher=teacher,
        level="beginner",
        price=0,
        duration_hours=1,
        status="draft",
    )
    c2 = Course.objects.create(
        title="Second meetup",
        slug="second-meetup",
        description="d",
        category=category,
        teacher=teacher,
        level="beginner",
        price=0,
        duration_hours=1,
        status="draft",
    )
    return c1, c2


def test_unsafe_raw_sql_demonstrates_predicate_bypass(two_courses):
    """Вразливий приклад ЛИШЕ для тестової БД."""
    payload = "' OR '1'='1"
    sql = f"SELECT id FROM courses_course WHERE title = '{payload}'"
    with connection.cursor() as cursor:
        cursor.execute(sql)
        unsafe_rows = cursor.fetchall()

    safe_rows = list(
        Course.objects.filter(title=payload).values_list("id", flat=True)
    )

    assert len(unsafe_rows) == 2
    assert safe_rows == []


def test_parameterized_raw_sql_treats_payload_as_one_title(
    two_courses, teacher, category
):
    """Параметризований raw-SQL: %s + params -> одне значення."""
    payload = "' OR '1'='1"
    matching = Course.objects.create(
        title=payload,
        slug="payload-course",
        description="d",
        category=category,
        teacher=teacher,
        level="beginner",
        price=0,
        duration_hours=1,
        status="draft",
    )

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM courses_course WHERE title = %s",
            [payload],
        )
        rows = [r[0] for r in cursor.fetchall()]

    assert rows == [matching.id]

    orm_rows = list(
        Course.objects.filter(title=payload).values_list("id", flat=True)
    )
    assert orm_rows == [matching.id]


def test_orm_icontains_does_not_allow_injection(two_courses):
    """Пошук через ORM: пейлоад не стає новою умовою."""
    payload = "' OR '1'='1"
    rows = Course.objects.filter(title__icontains=payload)
    assert rows.count() == 0


def test_apostrophe_in_search_does_not_cause_sql_error(two_courses):
    """Апостроф (O'Reilly) не ламає запит."""
    api = APIClient()
    api.force_authenticate(two_courses[0].teacher)
    resp = api.get("/api/courses/?search=O'Reilly")
    assert resp.status_code == 200
    assert resp.data["count"] == 0


def test_percent_is_wildcard_not_injection(two_courses):
    """% у пошуку екранується Django ORM і не є SQL Injection."""
    api = APIClient()
    api.force_authenticate(two_courses[0].teacher)
    resp = api.get("/api/courses/?search=%25")
    assert resp.status_code == 200
    assert resp.data["count"] == 0
