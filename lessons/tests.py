import pytest
from django.urls import reverse

from .models import Lesson, LessonMaterial

pytestmark = pytest.mark.django_db


def lesson_payload(course, **overrides):
    payload = {"course": course.id, "title": "Intro", "order": 1}
    payload.update(overrides)
    return payload


class TestLessons:
    def test_list_query_count_is_constant(
        self, api, make_course, django_assert_num_queries
    ):
        course = make_course()
        for i in range(3):
            Lesson.objects.create(course=course, title=f"L{i}", order=i)
        with django_assert_num_queries(2):
            assert api.get(reverse("lesson-list")).data["count"] == 3

        for i in range(3, 30):
            Lesson.objects.create(course=course, title=f"L{i}", order=i)
        with django_assert_num_queries(2):
            assert api.get(reverse("lesson-list")).data["count"] == 30

    def test_list_is_ordered_and_filterable_by_course(self, api, make_course):
        first, second = make_course(), make_course()
        Lesson.objects.create(course=first, title="B", order=2)
        Lesson.objects.create(course=first, title="A", order=1)
        Lesson.objects.create(course=second, title="Other", order=1)

        response = api.get(reverse("lesson-list"), {"course": first.id})
        assert [x["title"] for x in response.data["results"]] == ["A", "B"]
        assert response.data["results"][0]["course"] == first.id

    def test_create_returns_id_and_course(self, admin_api, make_course):
        course = make_course()
        response = admin_api.post(
            reverse("lesson-list"), lesson_payload(course), format="json"
        )
        assert response.status_code == 201
        assert response.data["id"]
        assert response.data["course"] == course.id

    def test_create_requires_authentication(self, api, make_course):
        course = make_course()
        response = api.post(
            reverse("lesson-list"), lesson_payload(course), format="json"
        )
        assert response.status_code == 401

    def test_negative_order_returns_400(self, admin_api, make_course):
        course = make_course()
        response = admin_api.post(
            reverse("lesson-list"), lesson_payload(course, order=-1), format="json"
        )
        assert response.status_code == 400

    def test_detail_prefetches_materials(
        self, api, make_course, django_assert_num_queries
    ):
        lesson = Lesson.objects.create(course=make_course(), title="L")
        for i in range(4):
            LessonMaterial.objects.create(
                lesson=lesson, title=f"M{i}", file=f"f{i}.pdf"
            )
        with django_assert_num_queries(2):  # урок + prefetch матеріалів
            response = api.get(reverse("lesson-detail", args=[lesson.id]))
        assert len(response.data["materials"]) == 4
