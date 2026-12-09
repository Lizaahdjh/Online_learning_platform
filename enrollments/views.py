from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from config.exceptions import (
    ConflictException,
    DomainValidationException,
    NotFoundException,
    UnprocessableException,
)
from config.mixins import ReadAfterWriteMixin

from .serializers import (
    EnrollmentCreateSerializer,
    EnrollmentListSerializer,
    EnrollmentUpdateSerializer,
)
from .services import EnrollmentService


class EnrollmentViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    lookup_value_regex = "[0-9]+"
    filterset_fields = ["status", "course", "student"]
    search_fields = ["student__username", "course__title"]
    ordering_fields = ["enrolled_at", "completed_at"]
    ordering = ["-enrolled_at", "-id"]
    read_serializer_class = EnrollmentListSerializer

    def get_queryset(self):
        return EnrollmentService.get_queryset()

    def get_serializer_class(self):
        if self.action == "create":
            return EnrollmentCreateSerializer
        if self.action in ("update", "partial_update"):
            return EnrollmentUpdateSerializer
        return EnrollmentListSerializer

    def perform_create(self, serializer):
        data = serializer.validated_data
        serializer.instance, _ = EnrollmentService.enroll_student(
            data["student"].pk, data["course"].pk
        )

    def perform_update(self, serializer):
        serializer.instance = EnrollmentService.change_status(
            serializer.instance, serializer.validated_data["status"]
        )

    def perform_destroy(self, instance):
        EnrollmentService.delete_enrollment(instance)

    @action(
        detail=False,
        methods=["post"],
        url_path=r"course/(?P<course_id>[0-9]+)",
        url_name="enroll-in-course",
    )
    def enroll_in_course(self, request, course_id=None):
        """
        POST /api/enrollments/course/{course_id}/
        Вкладений endpoint: записати поточного користувача на курс.
        Повертає registration + job_id.
        """
        try:
            enrollment, job_id = EnrollmentService.enroll_student(
                request.user.id, int(course_id)
            )
        except NotFoundException as exc:
            return Response(
                {
                    "type": "about:blank",
                    "title": "Ресурс не знайдено",
                    "status": 404,
                    "detail": str(exc.detail),
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except ConflictException as exc:
            return Response(
                {
                    "type": "about:blank",
                    "title": "Конфлікт",
                    "status": 409,
                    "detail": str(exc.detail),
                },
                status=status.HTTP_409_CONFLICT,
            )
        except (UnprocessableException, DomainValidationException) as exc:
            return Response(
                {
                    "type": "about:blank",
                    "title": "Помилка валідації",
                    "status": 422,
                    "detail": str(exc.detail),
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        serializer = EnrollmentListSerializer(enrollment)
        return Response(
            {
                "registration": serializer.data,
                "job_id": str(job_id),
            },
            status=status.HTTP_201_CREATED,
        )
