import logging

from django.db.models import Q
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from config.background_jobs import BackgroundJobType, QueueFullError, task_queue
from config.mixins import ReadAfterWriteMixin
from courses.models import Course
from users.permissions import IsLessonOwnerTeacherOrAdmin

from .models import LessonMaterial
from .serializers import (
    LessonDetailSerializer,
    LessonListSerializer,
    LessonMaterialSerializer,
    LessonWriteSerializer,
)
from .services import LessonService

logger = logging.getLogger(__name__)


@extend_schema_view(
    list=extend_schema(
        summary="Список уроків",
        description=(
            "Повертає пагінований список уроків. "
            "Фільтри: ?course=, ?lesson_type=, ?is_published=. "
            "Пошук: ?search=. Сортування: ?ordering=order."
        ),
    ),
    retrieve=extend_schema(
        summary="Деталі уроку",
        description="Повертає урок із вкладеними навчальними матеріалами.",
        responses={
            200: LessonDetailSerializer,
            404: OpenApiResponse(description="Урок не знайдено."),
        },
    ),
    create=extend_schema(
        summary="Створити урок",
        description="Створює урок. Доступно викладачам та адміністраторам.",
        responses={
            201: LessonDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
        },
    ),
    update=extend_schema(
        summary="Оновити урок",
        description="Повне оновлення уроку (PUT).",
        responses={
            200: LessonDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Урок не знайдено."),
        },
    ),
    partial_update=extend_schema(
        summary="Частково оновити урок",
        description="Часткове оновлення уроку (PATCH).",
        responses={
            200: LessonDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Урок не знайдено."),
        },
    ),
    destroy=extend_schema(
        summary="Видалити урок",
        description="Видаляє урок. Повертає 204 No Content.",
        responses={
            204: None,
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Урок не знайдено."),
        },
    ),
)
class LessonViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
    lookup_value_regex = "[0-9]+"
    filterset_fields = ["course", "lesson_type", "is_published"]
    search_fields = ["title", "description", "content"]
    ordering_fields = ["order", "duration_minutes", "created_at"]
    ordering = ["order", "id"]
    read_serializer_class = LessonDetailSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticatedOrReadOnly()]
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsLessonOwnerTeacherOrAdmin()]
        return [IsLessonOwnerTeacherOrAdmin()]

    def get_queryset(self):
        queryset = LessonService.get_queryset(detail=self.action == "retrieve")
        user = self.request.user

        if not user.is_authenticated:
            return queryset.filter(
                is_published=True,
                course__status=Course.Status.PUBLISHED,
            )

        if user.role == "student":
            return queryset.filter(
                is_published=True,
                course__status=Course.Status.PUBLISHED,
            )

        if user.role == "teacher":
            return queryset.filter(
                Q(
                    is_published=True,
                    course__status=Course.Status.PUBLISHED,
                )
                | Q(course__teacher=user)
            )

        if user.role == "admin":
            return queryset

        return queryset.none()

    def get_read_queryset(self):
        return LessonService.get_queryset(detail=True)

    def get_serializer_class(self):
        if self.action == "list":
            return LessonListSerializer
        if self.action == "retrieve":
            return LessonDetailSerializer
        return LessonWriteSerializer

    def perform_create(self, serializer):
        serializer.instance = LessonService.create_lesson(serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = LessonService.update_lesson(
            serializer.instance,
            serializer.validated_data,
        )

    def perform_destroy(self, instance):
        LessonService.delete_lesson(instance)

    @action(
        detail=True,
        methods=["post"],
        url_path="generate-description",
        url_name="generate-description",
        permission_classes=[IsLessonOwnerTeacherOrAdmin],
    )
    def generate_description(self, request, pk=None):
        lesson = self.get_object()
        topic = lesson.content[:200] if lesson.content else "загальна тема"

        try:
            job_id = task_queue.create_job(
                job_type=BackgroundJobType.GENERATE_LESSON_DESCRIPTION,
                payload={
                    "lesson_id": lesson.id,
                    "title": lesson.title,
                    "topic": topic,
                },
            )
        except QueueFullError:
            return Response(
                {"detail": "Черга фонових завдань переповнена. Спробуйте пізніше."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {"job_id": str(job_id), "status": "pending"},
            status=status.HTTP_202_ACCEPTED,
        )


@extend_schema_view(
    list=extend_schema(
        summary="Список матеріалів уроків",
        description="Повертає список матеріалів. Фільтр: ?lesson=.",
    ),
    retrieve=extend_schema(
        summary="Деталі матеріалу",
        description="Повертає метадані матеріалу та URL файлу.",
    ),
    create=extend_schema(
        summary="Завантажити матеріал",
        description=(
            "Завантажує файл через multipart/form-data. "
            "Дозволені формати: PDF, MP4, WEBM. "
            "Максимальний розмір задається FILE_UPLOAD_MAX_SIZE_MB."
        ),
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "lesson": {"type": "integer", "description": "ID уроку"},
                    "title": {"type": "string", "description": "Назва матеріалу"},
                    "file": {
                        "type": "string",
                        "format": "binary",
                        "description": "Файл PDF, MP4 або WEBM",
                    },
                },
                "required": ["lesson", "title", "file"],
            }
        },
        responses={
            201: LessonMaterialSerializer,
            400: OpenApiResponse(
                description="Помилка перевірки формату, вмісту або розміру файлу."
            ),
            401: OpenApiResponse(description="Потрібна автентифікація."),
            403: OpenApiResponse(
                description="Доступно лише викладачам та адміністраторам."
            ),
        },
    ),
    update=extend_schema(
        summary="Оновити матеріал",
        description="Оновлює дані матеріалу.",
    ),
    partial_update=extend_schema(
        summary="Частково оновити матеріал",
        description="Частково оновлює дані матеріалу.",
    ),
    destroy=extend_schema(
        summary="Видалити матеріал",
        description="Видаляє запис і фізичний файл.",
        responses={204: None},
    ),
)
class LessonMaterialViewSet(viewsets.ModelViewSet):
    queryset = LessonMaterial.objects.select_related("lesson")
    serializer_class = LessonMaterialSerializer
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ["lesson"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticatedOrReadOnly()]
        return [IsLessonOwnerTeacherOrAdmin()]

    def get_queryset(self):
        queryset = LessonMaterial.objects.select_related(
            "lesson",
            "lesson__course",
        )
        user = self.request.user

        if not user.is_authenticated:
            return queryset.filter(
                lesson__is_published=True,
                lesson__course__status=Course.Status.PUBLISHED,
            )

        if user.role == "student":
            return queryset.filter(
                lesson__is_published=True,
                lesson__course__status=Course.Status.PUBLISHED,
            )

        if user.role == "teacher":
            return queryset.filter(
                Q(
                    lesson__is_published=True,
                    lesson__course__status=Course.Status.PUBLISHED,
                )
                | Q(lesson__course__teacher=user)
            )

        if user.role == "admin":
            return queryset

        return queryset.none()

    def perform_destroy(self, instance):
        stored_file = instance.file
        instance.delete()

        if stored_file:
            stored_file.delete(save=False)
