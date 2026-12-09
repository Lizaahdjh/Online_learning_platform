import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from users.models import User

from .models import Enrollment

pytestmark = pytest.mark.django_db


def enroll_url(course):
    return reverse("enrollment-enroll-in-course", kwargs={"course_id": course.id})


class TestEnrollInCourse:
    def test_student_enrolls_in_published_course(
        self, student_api, make_course, student
    ):
        course = make_course(status="published")
        response = student_api.post(enroll_url(course))
        assert response.status_code == 201
        # Перевіряємо вкладену структуру: registration + job_id
        assert response.data["registration"]["student"] == student.id
        assert response.data["registration"]["status"] == "active"
        assert "job_id" in response.data

    def test_anonymous_gets_401(self, api, make_course):
        course = make_course(status="published")
        assert api.post(enroll_url(course)).status_code == 401

    def test_draft_course_returns_422(self, student_api, make_course):
        course = make_course()  # draft
        response = student_api.post(enroll_url(course))
        assert response.status_code == 422

    def test_teacher_cannot_enroll(self, teacher, make_course):
        course = make_course(status="published")
        client = APIClient()
        client.force_authenticate(teacher)
        assert client.post(enroll_url(course)).status_code == 422

    def test_duplicate_returns_409(self, student_api, make_course):
        course = make_course(status="published")
        assert student_api.post(enroll_url(course)).status_code == 201
        response = student_api.post(enroll_url(course))
        assert response.status_code == 409
        assert Enrollment.objects.count() == 1

    def test_unknown_course_returns_404(self, student_api):
        response = student_api.post("/api/enrollments/course/99999/")
        assert response.status_code == 404

    def test_cancelled_enrollment_is_reactivated(
        self, student_api, make_course, student
    ):
        course = make_course(status="published")
        Enrollment.objects.create(
            student=student, course=course, status=Enrollment.Status.CANCELLED
        )
        response = student_api.post(enroll_url(course))
        assert response.status_code == 201
        assert response.data["registration"]["status"] == "active"
        assert Enrollment.objects.count() == 1


class TestEnrollmentCrud:
    def test_create_via_collection(self, admin_api, make_course, student):
        course = make_course(status="published")
        response = admin_api.post(
            reverse("enrollment-list"),
            {"student": student.id, "course": course.id},
            format="json",
        )
        assert response.status_code == 201
        assert response.data["id"]
        assert response.data["course_title"] == course.title

        again = admin_api.post(
            reverse("enrollment-list"),
            {"student": student.id, "course": course.id},
            format="json",
        )
        assert again.status_code == 409

    def test_create_with_non_student_returns_422(self, admin_api, make_course, teacher):
        course = make_course(status="published")
        response = admin_api.post(
            reverse("enrollment-list"),
            {"student": teacher.id, "course": course.id},
            format="json",
        )
        assert response.status_code == 422

    def test_status_can_change_even_if_course_is_archived(
        self, admin_api, make_course, student
    ):
        """Регресія: раніше PATCH статусу на архівному курсі давав 400."""
        course = make_course(status="published")
        enrollment = Enrollment.objects.create(student=student, course=course)
        course.status = "archived"
        course.save()

        response = admin_api.patch(
            reverse("enrollment-detail", args=[enrollment.id]),
            {"status": "completed"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["status"] == "completed"
        assert response.data["completed_at"] is not None

    def test_patch_cannot_change_student_or_course(
        self, admin_api, make_course, student
    ):
        course = make_course(status="published")
        other = make_course(status="published")
        enrollment = Enrollment.objects.create(student=student, course=course)
        admin_api.patch(
            reverse("enrollment-detail", args=[enrollment.id]),
            {"course": other.id},
            format="json",
        )
        enrollment.refresh_from_db()
        assert enrollment.course_id == course.id

    def test_delete(self, admin_api, make_course, student):
        course = make_course(status="published")
        enrollment = Enrollment.objects.create(student=student, course=course)
        response = admin_api.delete(reverse("enrollment-detail", args=[enrollment.id]))
        assert response.status_code == 204


class TestEnrollmentList:
    def test_query_count_is_constant(
        self, admin_api, make_course, django_assert_num_queries
    ):
        course = make_course(status="published")
        for i in range(3):
            user = User.objects.create_user(f"s{i}", password="p", role="student")
            Enrollment.objects.create(student=user, course=course)
        with django_assert_num_queries(2):  # COUNT + сторінка (JOIN student, course)
            response = admin_api.get(reverse("enrollment-list"))
        assert response.data["count"] == 3

        for i in range(3, 20):
            user = User.objects.create_user(f"s{i}", password="p", role="student")
            Enrollment.objects.create(student=user, course=course)
        with django_assert_num_queries(2):
            response = admin_api.get(reverse("enrollment-list"))
        assert response.data["count"] == 20

    def test_filter_by_course_and_status(self, admin_api, make_course, student):
        first = make_course(status="published")
        second = make_course(status="published")
        Enrollment.objects.create(student=student, course=first)
        Enrollment.objects.create(
            student=student, course=second, status=Enrollment.Status.COMPLETED
        )
        url = reverse("enrollment-list")
        assert admin_api.get(url, {"course": first.id}).data["count"] == 1
        assert admin_api.get(url, {"status": "completed"}).data["count"] == 1

    def test_course_without_enrollments_returns_empty_page(
        self, admin_api, make_course
    ):
        course = make_course(status="published")
        response = admin_api.get(reverse("enrollment-list"), {"course": course.id})
        assert response.status_code == 200
        assert response.data["count"] == 0
        assert response.data["results"] == []
