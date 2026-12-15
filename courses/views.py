from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import FileResponse
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from config.mixins import ReadAfterWriteMixin
from users.permissions import CoursePermission

from .filters import CourseFilter
from .models import Course
from .serializers import (
    CourseDetailSerializer,
    CourseListSerializer,
    CourseWriteSerializer,
)
from .services import CourseService
from .validators import validate_course_cover


@extend_schema_view(
    create=extend_schema(
        responses={
            201: CourseDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
        }
    ),
    retrieve=extend_schema(
        responses={
            200: CourseDetailSerializer,
            404: OpenApiResponse(description="Курс не знайдено."),
        }
    ),
    update=extend_schema(
        responses={
            200: CourseDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Курс не знайдено."),
        }
    ),
    partial_update=extend_schema(
        responses={
            200: CourseDetailSerializer,
            400: OpenApiResponse(description="Помилка валідації."),
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Курс не знайдено."),
        }
    ),
    destroy=extend_schema(
        responses={
            204: None,
            401: OpenApiResponse(description="Користувач не авторизований."),
            403: OpenApiResponse(description="Недостатньо прав."),
            404: OpenApiResponse(description="Курс не знайдено."),
        }
    ),
)
class CourseViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
    """
    CRUD для курсів. Контролер лише приймає/віддає HTTP:
    запити до БД — у CourseRepository, бізнес-правила — у CourseService.
    """

    permission_classes = [CoursePermission]
    lookup_value_regex = "[0-9]+"
    filterset_class = CourseFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "price", "duration_hours", "title"]
    ordering = ["-created_at", "-id"]
    read_serializer_class = CourseDetailSerializer

    def get_queryset(self):
        queryset = CourseService.get_queryset(detail=self.action == "retrieve")
        user = self.request.user

        if not user.is_authenticated:
            return queryset.filter(status=Course.Status.PUBLISHED)

        if user.role == "student":
            return queryset.filter(status=Course.Status.PUBLISHED)

        if user.role == "teacher":
            return queryset.filter(Q(status=Course.Status.PUBLISHED) | Q(teacher=user))

        if user.role == "admin":
            return queryset

        return queryset.none()

    def get_read_queryset(self):
        return CourseService.get_queryset(detail=True)

    def get_serializer_class(self):
        if self.action == "list":
            return CourseListSerializer
        if self.action == "retrieve":
            return CourseDetailSerializer
        return CourseWriteSerializer

    def perform_create(self, serializer):
        data = serializer.validated_data.copy()

        if self.request.user.role == "teacher":
            data["teacher"] = self.request.user

        serializer.instance = CourseService.create_course(data)

    def perform_update(self, serializer):
        data = serializer.validated_data.copy()

        if self.request.user.role == "teacher":
            data.pop("teacher", None)

        serializer.instance = CourseService.update_course(serializer.instance, data)

    def perform_destroy(self, instance):
        CourseService.delete_course(instance)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        """POST /api/courses/{id}/publish/ — опублікувати курс (потрібен ≥1 урок)."""
        course = self.get_object()
        CourseService.publish_course(course.pk)
        fresh = self.get_read_queryset().get(pk=course.pk)
        return Response(self.get_read_serializer(fresh).data)


@extend_schema_view(
    create=extend_schema(
        summary="Завантажити обкладинку курсу",
        description=(
            "Завантажує обкладинку курсу (JPEG/PNG до 5 MB). "
            "Вимагає `multipart/form-data` з полем `image`."
        ),
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "image": {
                        "type": "string",
                        "format": "binary",
                        "description": "Файл обкладинки (JPEG/PNG, до 5 MB)",
                    },
                },
                "required": ["image"],
            }
        },
        responses={
            201: OpenApiResponse(description="Обкладинку успішно завантажено."),
            400: OpenApiResponse(description="Помилка валідації файлу."),
            403: OpenApiResponse(description="Доступ заборонено (не teacher/admin)."),
            404: OpenApiResponse(description="Курс не знайдено."),
        },
    ),
    retrieve=extend_schema(
        summary="Отримати обкладинку курсу",
        description="Повертає файл обкладинки з правильним Content-Type.",
        responses={
            200: OpenApiResponse(description="Файл обкладинки."),
            404: OpenApiResponse(description="У курсу немає обкладинки."),
        },
    ),
)
class CourseCoverViewSet(viewsets.ViewSet):
    """
    Окремий ViewSet для обкладинки курсу.
    Маршрути:
      - POST /api/courses/{course_pk}/cover/ — завантажити (teacher/admin)
      - GET  /api/courses/{course_pk}/cover/ — отримати (публічно)
    """

    lookup_value_regex = "[0-9]+"

    def get_course(self, request, course_pk=None):
        return Course.objects.filter(pk=course_pk).first()

    def create(self, request, course_pk=None):
        """POST /api/courses/{course_pk}/cover/"""
        course = self.get_course(request, course_pk)
        if not course:
            return Response(
                {"detail": "Курс не знайдено."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not request.user.is_authenticated or request.user.role not in [
            "teacher",
            "admin",
        ]:
            return Response(
                {"detail": "Доступ заборонено."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if request.user.role == "teacher" and course.teacher_id != request.user.id:
            return Response(
                {"detail": "Ви можете змінювати обкладинку лише власного курсу."},
                status=status.HTTP_403_FORBIDDEN,
            )

        file = request.FILES.get("image")
        if not file:
            return Response(
                {"detail": "Поле 'image' обов'язкове."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_course_cover(file)
        except ValidationError as exc:
            return Response(
                {"detail": exc.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if course.image:
            course.image.delete(save=False)

        course.image = file
        course.save()
        return Response(
            {"image": course.image.url},
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, course_pk=None):
        """GET /api/courses/{course_pk}/cover/"""
        course = self.get_course(request, course_pk)
        if not course:
            return Response(
                {"detail": "Курс не знайдено."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not course.image:
            return Response(
                {"detail": "У курсу немає обкладинки."},
                status=status.HTTP_404_NOT_FOUND,
            )
        content_type = (
            "image/jpeg" if course.image.name.endswith(".jpg") else "image/png"
        )
        return FileResponse(course.image.open("rb"), content_type=content_type)
