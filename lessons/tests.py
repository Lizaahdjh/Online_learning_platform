import os

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Lesson, LessonMaterial

pytestmark = pytest.mark.django_db


def lesson_payload(course, **overrides):
    payload = {
        "course": course.id,
        "title": "Intro",
        "order": 1,
    }
    payload.update(overrides)
    return payload


class TestLessons:
    def test_list_query_count_is_constant(
        self, api, make_course, django_assert_num_queries
    ):
        course = make_course()

        for i in range(3):
            Lesson.objects.create(
                course=course,
                title=f"L{i}",
                order=i,
            )

        with django_assert_num_queries(2):
            assert api.get(reverse("lesson-list")).data["count"] == 3

        for i in range(3, 30):
            Lesson.objects.create(
                course=course,
                title=f"L{i}",
                order=i,
            )

        with django_assert_num_queries(2):
            assert api.get(reverse("lesson-list")).data["count"] == 30

    def test_list_is_ordered_and_filterable_by_course(self, api, make_course):
        first, second = make_course(), make_course()

        Lesson.objects.create(course=first, title="B", order=2)
        Lesson.objects.create(course=first, title="A", order=1)
        Lesson.objects.create(course=second, title="Other", order=1)

        response = api.get(
            reverse("lesson-list"),
            {"course": first.id},
        )

        assert [item["title"] for item in response.data["results"]] == ["A", "B"]

        assert response.data["results"][0]["course"] == first.id

    def test_create_returns_id_and_course(self, admin_api, make_course):
        course = make_course()

        response = admin_api.post(
            reverse("lesson-list"),
            lesson_payload(course),
            format="json",
        )

        assert response.status_code == 201
        assert response.data["id"]
        assert response.data["course"] == course.id

        assert Lesson.objects.filter(
            id=response.data["id"],
            course=course,
            title="Intro",
        ).exists()

    def test_create_requires_authentication(self, api, make_course):
        course = make_course()

        response = api.post(
            reverse("lesson-list"),
            lesson_payload(course),
            format="json",
        )

        assert response.status_code in (401, 403)

    def test_negative_order_returns_400(self, admin_api, make_course):
        course = make_course()

        response = admin_api.post(
            reverse("lesson-list"),
            lesson_payload(course, order=-1),
            format="json",
        )

        assert response.status_code == 400

    def test_detail_prefetches_materials(
        self, api, make_course, django_assert_num_queries
    ):
        lesson = Lesson.objects.create(
            course=make_course(),
            title="L",
        )

        for i in range(4):
            LessonMaterial.objects.create(
                lesson=lesson,
                title=f"M{i}",
                file=f"f{i}.pdf",
            )

        with django_assert_num_queries(2):
            response = api.get(reverse("lesson-detail", args=[lesson.id]))

        assert len(response.data["materials"]) == 4


class TestLessonMaterialUpload:
    @pytest.fixture
    def teacher_api(self, teacher):
        client = APIClient()
        client.force_authenticate(teacher)
        return client

    @pytest.fixture
    def lesson(self, make_course):
        return Lesson.objects.create(
            course=make_course(),
            title="File Lesson",
        )

    @pytest.fixture
    def media_root(self, tmp_path, settings):
        settings.MEDIA_ROOT = tmp_path / "test-media"
        return settings.MEDIA_ROOT

    def test_upload_pdf_success(self, teacher_api, lesson, media_root):
        content = b"%PDF-1.4\n%test content"

        uploaded_file = SimpleUploadedFile(
            "test.pdf",
            content,
            content_type="application/pdf",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Test PDF",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 201
        assert LessonMaterial.objects.count() == 1

        material = LessonMaterial.objects.get(id=response.data["id"])

        with material.file.open("rb") as saved_file:
            assert saved_file.read() == content

    def test_upload_mp4_success(self, teacher_api, lesson, media_root):
        content = b"\x00\x00\x00\x18ftypmp42" b"\x00\x00\x00\x00mp42isom"

        uploaded_file = SimpleUploadedFile(
            "test.mp4",
            content,
            content_type="video/mp4",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Test Video",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 201
        assert LessonMaterial.objects.count() == 1

    def test_upload_wrong_extension_returns_400(self, teacher_api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "test.exe",
            b"bad content",
            content_type="application/octet-stream",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Bad File",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_wrong_mime_type_returns_400(self, teacher_api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "test.pdf",
            b"%PDF-1.4\ncontent",
            content_type="text/plain",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Wrong MIME",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_invalid_signature_returns_400(
        self, teacher_api, lesson, media_root
    ):
        uploaded_file = SimpleUploadedFile(
            "fake.pdf",
            b"this is not a pdf",
            content_type="application/pdf",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Fake PDF",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_empty_file_returns_400(self, teacher_api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "empty.pdf",
            b"",
            content_type="application/pdf",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Empty",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_upload_file_too_large_returns_400(
        self, teacher_api, lesson, media_root, settings
    ):
        settings.FILE_UPLOAD_MAX_SIZE_MB = 1

        content = b"0" * (1024 * 1024 + 1)

        uploaded_file = SimpleUploadedFile(
            "big.pdf",
            content,
            content_type="application/pdf",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Big",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 400
        assert LessonMaterial.objects.count() == 0

    def test_anonymous_cannot_upload(self, api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "test.pdf",
            b"%PDF-1.4",
            content_type="application/pdf",
        )

        response = api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "No Auth",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code in (401, 403)
        assert LessonMaterial.objects.count() == 0

    def test_student_cannot_upload(self, student_api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "test.pdf",
            b"%PDF-1.4",
            content_type="application/pdf",
        )

        response = student_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Student",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 403
        assert LessonMaterial.objects.count() == 0

    def test_download_file_is_saved_on_disk(self, teacher_api, lesson, media_root):
        content = b"%PDF-1.4\nDownload test"

        uploaded_file = SimpleUploadedFile(
            "download.pdf",
            content,
            content_type="application/pdf",
        )

        response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Download",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert response.status_code == 201

        material = LessonMaterial.objects.get(id=response.data["id"])

        assert material.file.url.startswith("/media/lesson_materials/")
        assert os.path.exists(material.file.path)

        with material.file.open("rb") as saved_file:
            assert saved_file.read() == content

    def test_delete_file_removes_from_disk(self, teacher_api, lesson, media_root):
        uploaded_file = SimpleUploadedFile(
            "delete.pdf",
            b"%PDF-1.4\nDelete test",
            content_type="application/pdf",
        )

        create_response = teacher_api.post(
            reverse("lesson-material-list"),
            {
                "lesson": lesson.id,
                "title": "Delete",
                "file": uploaded_file,
            },
            format="multipart",
        )

        assert create_response.status_code == 201

        material = LessonMaterial.objects.get(id=create_response.data["id"])
        file_path = material.file.path

        response = teacher_api.delete(
            reverse(
                "lesson-material-detail",
                args=[material.id],
            )
        )

        assert response.status_code == 204
        assert not LessonMaterial.objects.filter(id=material.id).exists()
        assert not os.path.exists(file_path)
