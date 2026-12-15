import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from courses.exceptions import InvalidTeacherError
from courses.models import Category, Course
from courses.services import CourseService
from users.models import User


@pytest.mark.django_db
class TestCourseCover:
    @pytest.fixture
    def teacher_api(self, teacher):
        client = APIClient()
        client.force_authenticate(teacher)
        return client

    @pytest.fixture
    def course(self, make_course, teacher):
        return make_course(teacher=teacher)

    def test_upload_jpeg_cover(self, teacher_api, course):
        jpeg_content = bytes.fromhex(
            "ffd8ffe000104a46494600010100000100010000ffdb00430008060607060508070707"
            "090908080a0c140d0c0b0b0c1912130f141d1a1f1e1d1a1c1c20242e2720222c231c1c"
            "28372f2c31343434341f27393d38323c2e333432ffc0000b080001000101011100ffc400"
            "1f0000010501010101010100000000000000000102030405060708090a0bffc400b51000"
            "02010303020403050504040000017d010203000411051221314106135161072271143281"
            "91a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a"
            "434445464748494a535455565758595a636465666768696a737475767778797a83848586"
            "8788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6"
            "c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9faffda00"
            "0c03010002110311003f00fefe2803ffd9"
        )
        file = SimpleUploadedFile("cover.jpg", jpeg_content, content_type="image/jpeg")
        response = teacher_api.post(
            reverse("course-cover", args=[course.id]),
            {"image": file},
            format="multipart",
        )
        assert response.status_code == 201
        assert "image" in response.data
        course.refresh_from_db()
        assert course.image

    def test_upload_wrong_extension_returns_400(self, teacher_api, course):
        file = SimpleUploadedFile(
            "cover.exe", b"bad", content_type="application/octet-stream"
        )
        response = teacher_api.post(
            reverse("course-cover", args=[course.id]),
            {"image": file},
            format="multipart",
        )
        assert response.status_code == 400

    @override_settings(FILE_UPLOAD_MAX_SIZE_MB=5)
    def test_upload_too_large_returns_400(self, teacher_api, course):
        big_content = b"0" * (6 * 1024 * 1024)  # 6 MB > 5 MB
        file = SimpleUploadedFile("big.jpg", big_content, content_type="image/jpeg")
        response = teacher_api.post(
            reverse("course-cover", args=[course.id]),
            {"image": file},
            format="multipart",
        )
        assert response.status_code == 400

    def test_get_cover_returns_file(self, teacher_api, course):
        jpeg_content = b"\xff\xd8\xff\xe0\x00\x10JFIF..."
        file = SimpleUploadedFile("cover.jpg", jpeg_content, content_type="image/jpeg")
        teacher_api.post(
            reverse("course-cover", args=[course.id]),
            {"image": file},
            format="multipart",
        )
        response = teacher_api.get(reverse("course-cover", args=[course.id]))
        assert response.status_code == 200
        assert response["Content-Type"].startswith("image/")

    def test_get_cover_without_image_returns_404(self, teacher_api, course):
        response = teacher_api.get(reverse("course-cover", args=[course.id]))
        assert response.status_code == 404


@pytest.mark.django_db
class TestCourseNPlusOne:
    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def data(self):
        teacher = User.objects.create_user(
            username="teacher1", password="pass", role=User.Role.TEACHER
        )
        cat = Category.objects.create(name="Backend")
        for i in range(5):
            Course.objects.create(
                title=f"Course {i}",
                description="desc",
                category=cat,
                teacher=teacher,
                price=(i + 1) * 10,
                status=Course.Status.PUBLISHED,
            )
        return {"teacher": teacher, "category": cat}

    def test_course_list_num_queries(self, client, data, django_assert_num_queries):
        with django_assert_num_queries(2):
            response = client.get(reverse("course-list"))
        assert response.status_code == 200
        assert response.data["count"] == 5

    def test_course_list_deterministic_ordering(self, client, data):
        response = client.get(reverse("course-list") + "?ordering=-price")
        assert response.status_code == 200
        results = response.data["results"]
        prices = [float(c["price"]) for c in results]
        assert prices == sorted(prices, reverse=True)


@pytest.mark.django_db
class TestCoursePermissions:
    @pytest.fixture
    def second_teacher(self):
        return User.objects.create_user(
            username="second_teacher",
            password="pass",
            role=User.Role.TEACHER,
        )

    @pytest.fixture
    def own_course(self, make_course, teacher):
        return make_course(teacher=teacher)

    @pytest.fixture
    def other_course(self, make_course, second_teacher):
        return make_course(
            title="Other Course",
            teacher=second_teacher,
            status="published",
        )

    @pytest.fixture
    def teacher_api(self, teacher):
        client = APIClient()
        client.force_authenticate(user=teacher)
        return client

    def test_teacher_cannot_update_other_course(self, teacher_api, other_course):
        response = teacher_api.patch(
            reverse("course-detail", args=[other_course.id]),
            {"title": "Changed title"},
            format="json",
        )
        assert response.status_code == 403
        other_course.refresh_from_db()
        assert other_course.title == "Other Course"

    def test_teacher_cannot_delete_other_course(self, teacher_api, other_course):
        response = teacher_api.delete(reverse("course-detail", args=[other_course.id]))
        assert response.status_code == 403
        assert Course.objects.filter(pk=other_course.pk).exists()

    def test_teacher_cannot_reassign_own_course(
        self, teacher_api, own_course, second_teacher
    ):
        response = teacher_api.patch(
            reverse("course-detail", args=[own_course.id]),
            {"teacher": second_teacher.id},
            format="json",
        )
        assert response.status_code == 200
        own_course.refresh_from_db()
        assert own_course.teacher_id != second_teacher.id

    def test_teacher_cannot_upload_cover_to_other_course(
        self, teacher_api, other_course
    ):
        response = teacher_api.post(
            reverse("course-cover", args=[other_course.id]),
            {},
            format="multipart",
        )
        assert response.status_code == 403

    def test_admin_can_reassign_course(self, admin_api, other_course, teacher):
        response = admin_api.patch(
            reverse("course-detail", args=[other_course.id]),
            {"teacher": teacher.id},
            format="json",
        )
        assert response.status_code == 200
        other_course.refresh_from_db()
        assert other_course.teacher_id == teacher.id

    def test_student_cannot_update_course(self, student, other_course):
        client = APIClient()
        client.force_authenticate(user=student)
        response = client.patch(
            reverse("course-detail", args=[other_course.id]),
            {"title": "Changed title"},
            format="json",
        )
        assert response.status_code == 403

    def test_anonymous_can_view_courses(self, other_course):
        client = APIClient()
        response = client.get(reverse("course-list"))
        assert response.status_code == 200


@pytest.mark.django_db
class TestValidation:
    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def data(self):
        teacher = User.objects.create_user(
            username="teacher2",
            password="pass",
            role=User.Role.TEACHER,
        )
        cat = Category.objects.create(name="Frontend")
        return {"teacher": teacher, "category": cat}

    def test_create_course_empty_title_returns_400(self, client, data):
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "beginner",
            "price": "0.00",
            "duration_hours": 0,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        assert response.data["type"] == "about:blank"
        assert response.data["title"] == "Помилка валідації"
        assert "invalid_params" in response.data
        assert any(p["name"] == "title" for p in response.data["invalid_params"])

    def test_create_course_negative_price_returns_400(self, client, data):
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "Valid Title",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "beginner",
            "price": "-10.00",
            "duration_hours": 10,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        assert any(p["name"] == "price" for p in response.data["invalid_params"])

    def test_create_advanced_course_free_returns_400(self, client, data):
        """Бізнес-правило: advanced-курс не може бути безкоштовним."""
        client.force_authenticate(user=data["teacher"])
        payload = {
            "title": "Advanced Course",
            "description": "desc",
            "category": data["category"].id,
            "teacher": data["teacher"].id,
            "level": "advanced",
            "price": "0.00",
            "duration_hours": 10,
        }
        response = client.post(reverse("course-list"), payload, format="json")
        assert response.status_code == 400
        assert any(p["name"] == "price" for p in response.data["invalid_params"])

    def test_course_not_found_returns_404(self, client):
        response = client.get(reverse("course-detail", args=[99999]))
        assert response.status_code == 404
        assert response.data["title"] == "Ресурс не знайдено"

    def test_response_has_trace_id(self, client, data):
        response = client.get(reverse("course-detail", args=[99999]))
        assert "traceId" in response.data


@pytest.mark.django_db
class TestCourseService:
    def test_admin_cannot_be_assigned_as_course_teacher(self, admin_user):
        with pytest.raises(InvalidTeacherError):
            CourseService._ensure_teacher(admin_user)
