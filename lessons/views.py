from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import viewsets
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly

from config.mixins import ReadAfterWriteMixin
from users.permissions import IsTeacherOrAdmin

from .models import LessonMaterial
from .serializers import (
    LessonDetailSerializer,
    LessonListSerializer,
    LessonMaterialSerializer,
    LessonWriteSerializer,
)
from .services import LessonService


# ==========================================
# 1. LessonViewSet (для уроків)
# ==========================================
@extend_schema_view(
    list=extend_schema(
        summary="Список уроків",
        description=(
            "Повертає пагінований список уроків. "
            "Підтримує фільтри: `?course=`, `?lesson_type=`, `?is_published=`. "
            "Пошук: `?search=`. Сортування: `?ordering=order`."
        ),
    ),
    retrieve=extend_schema(
        summary="Деталі уроку",
        description="Повертає урок із вкладеними матеріалами (1:N).",
    ),
    create=extend_schema(
        summary="Створити урок",
        description="Створює новий урок. Доступно лише викладачам та адміністраторам.",
        responses={201: LessonDetailSerializer},
    ),
    update=extend_schema(
        summary="Оновити урок",
        description="Повне оновлення уроку (PUT).",
    ),
    partial_update=extend_schema(
        summary="Часткове оновлення уроку",
        description="Часткове оновлення уроку (PATCH).",
    ),
    destroy=extend_schema(
        summary="Видалити урок",
        description="Видаляє урок. Повертає 204 No Content.",
        responses={204: None},
    ),
)
class LessonViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
    """
    CRUD для уроків.
    - list: без JOIN (course_id віддається як id);
    - retrieve: + prefetch матеріалів (2 запити);
    - create/update/destroy: окремий write-серіалізатор.
    """

    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_value_regex = "[0-9]+"
    filterset_fields = ["course", "lesson_type", "is_published"]
    search_fields = ["title", "description", "content"]
    ordering_fields = ["order", "duration_minutes", "created_at"]
    ordering = ["order", "id"]
    read_serializer_class = LessonDetailSerializer

    def get_queryset(self):
        return LessonService.get_queryset(detail=self.action == "retrieve")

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
            serializer.instance, serializer.validated_data
        )

    def perform_destroy(self, instance):
        LessonService.delete_lesson(instance)


# ==========================================
# 2. LessonMaterialViewSet (для файлів)
# ==========================================
@extend_schema_view(
    list=extend_schema(
        summary="Список матеріалів уроків",
        description="Повертає список файлів-матеріалів. Фільтр: `?lesson=`.",
    ),
    retrieve=extend_schema(
        summary="Деталі матеріалу",
        description="Повертає метадані файлу (title, URL, uploaded_at).",
    ),
    create=extend_schema(
        summary="Завантажити матеріал",
        description=(
            "Завантажує файл матеріалу уроку. "
            "Дозволені розширення: `.pdf`, `.mp4`, `.webm`. "
            "Максимальний розмір: 50 MB."
        ),
        # Явна схема, щоб Swagger показав кнопку "Choose File"
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "lesson": {"type": "integer", "description": "ID уроку"},
                    "title": {"type": "string", "description": "Назва матеріалу"},
                    "file": {
                        "type": "string",
                        "format": "binary",
                        "description": "Файл (PDF, MP4, WEBM)",
                    },
                },
                "required": ["lesson", "title", "file"],
            }
        },
        responses={
            201: LessonMaterialSerializer,
            400: OpenApiResponse(
                description="Помилка валідації (розширення/розмір/тип файлу)."
            ),
        },
    ),
    update=extend_schema(
        summary="Оновити матеріал",
        description="Оновлює назву файлу (без повторного завантаження).",
    ),
    partial_update=extend_schema(
        summary="Часткове оновлення матеріалу",
        description="Часткове оновлення (PATCH).",
    ),
    destroy=extend_schema(
        summary="Видалити матеріал",
        description="Видаляє матеріал. Повертає 204 No Content.",
        responses={204: None},
    ),
)
class LessonMaterialViewSet(viewsets.ModelViewSet):
    """
    CRUD для матеріалів уроків (завантаження файлів).
    Підтримує multipart/form-data через MultiPartParser.
    """

    queryset = LessonMaterial.objects.select_related("lesson")
    serializer_class = LessonMaterialSerializer
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ["lesson"]

    def get_permissions(self):
        """
        - list/retrieve: доступно всім авторизованим (студенти читають матеріали).
        - create/update/partial_update/destroy: лише викладачам та адмінам.
        """
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsTeacherOrAdmin()]
