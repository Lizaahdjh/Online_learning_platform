import os

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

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


# ==========================================
# НОВІ ТЕСТИ ДЛЯ ФАЙЛІВ (LessonMaterial)
# ==========================================
class TestLessonMaterialUpload:
    @pytest.fixture
    def teacher_api(self, teacher):
        client = APIClient()
        client.force_authenticate(teacher)
        return client

    @pytest.fixture
    def lesson(self, make_course):
        return Lesson.objects.create(course=make_course(), title="File Lesson")

    def test_upload_pdf_success(self, teacher_api, lesson):
        pdf_content = b"%PDF-1.4\n%fake pdf content"
        file = SimpleUploadedFile(
            "test.pdf", pdf_content, content_type="application/pdf"
        )
        response = teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Test PDF", "file": file},
            format="multipart",
        )
        assert response.status_code == 201
        assert response.data["id"]
        assert LessonMaterial.objects.count() == 1
        material = LessonMaterial.objects.first()
        assert material.file.name.endswith(".pdf")
        assert material.file.read() == pdf_content

    def test_upload_mp4_success(self, teacher_api, lesson):
        video_content = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
        file = SimpleUploadedFile("test.mp4", video_content, content_type="video/mp4")
        response = teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Test Video", "file": file},
            format="multipart",
        )
        assert response.status_code == 201
        assert LessonMaterial.objects.count() == 1

    def test_upload_wrong_extension_returns_400(self, teacher_api, lesson):
        file = SimpleUploadedFile(
            "test.exe", b"bad content", content_type="application/octet-stream"
        )
        response = teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Bad File", "file": file},
            format="multipart",
        )
        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_empty_file_returns_400(self, teacher_api, lesson):
        file = SimpleUploadedFile("empty.pdf", b"", content_type="application/pdf")
        response = teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Empty", "file": file},
            format="multipart",
        )
        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_file_too_large_returns_400(self, teacher_api, lesson):
        big_content = b"0" * (51 * 1024 * 1024)
        file = SimpleUploadedFile(
            "big.pdf", big_content, content_type="application/pdf"
        )
        response = teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Big", "file": file},
            format="multipart",
        )
        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_anonymous_cannot_upload(self, api, lesson):
        file = SimpleUploadedFile(
            "test.pdf", b"%PDF-1.4", content_type="application/pdf"
        )
        response = api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "No Auth", "file": file},
            format="multipart",
        )
        assert response.status_code == 401

    def test_student_cannot_upload(self, student_api, lesson):
        file = SimpleUploadedFile(
            "test.pdf", b"%PDF-1.4", content_type="application/pdf"
        )
        response = student_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Student", "file": file},
            format="multipart",
        )
        assert response.status_code == 403

    def test_download_file(self, teacher_api, lesson):
        pdf_content = b"%PDF-1.4\nTest"
        file = SimpleUploadedFile(
            "download.pdf", pdf_content, content_type="application/pdf"
        )
        teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Download", "file": file},
            format="multipart",
        )
        material = LessonMaterial.objects.first()
        assert material.file.url.startswith("/media/lesson_materials/")
        # Перевіряємо, що файл фізично існує
        assert os.path.exists(material.file.path)

    def test_delete_file_removes_from_disk(self, teacher_api, lesson):
        file = SimpleUploadedFile(
            "delete.pdf", b"%PDF-1.4", content_type="application/pdf"
        )
        teacher_api.post(
            reverse("lesson-material-list"),
            {"lesson": lesson.id, "title": "Delete", "file": file},
            format="multipart",
        )
        material = LessonMaterial.objects.first()
        file_path = material.file.path

        response = teacher_api.delete(
            reverse("lesson-material-detail", args=[material.id])
        )
        assert response.status_code == 204
        assert LessonMaterial.objects.count() == 0
        assert not os.path.exists(file_path)
