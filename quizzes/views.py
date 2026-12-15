from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from users.permissions import IsTeacherOrAdmin

from .exceptions import AttemptsExhaustedError, QuizNotFoundError, QuizNotPublishedError
from .models import Quiz
from .serializers import (
    QuizAttemptSerializer,
    QuizDetailSerializer,
    QuizListSerializer,
    QuizWriteSerializer,
    SubmitAttemptSerializer,
)
from .services import QuizService


@extend_schema_view(
    list=extend_schema(
        summary="Список тестів",
        description="Повертає тести; фільтр `?lesson=`.",
        responses={200: QuizListSerializer(many=True)},
    ),
    retrieve=extend_schema(
        summary="Деталі тесту",
        description="Повертає тест із запитаннями.",
        responses={
            200: QuizDetailSerializer,
            404: OpenApiResponse(description="Тест не знайдено."),
        },
    ),
    create=extend_schema(
        summary="Створити тест",
        description="Доступно teacher/admin.",
        responses={
            201: QuizDetailSerializer,
            403: OpenApiResponse(description="Недостатньо прав."),
        },
    ),
)
class QuizViewSet(viewsets.ModelViewSet):
    lookup_value_regex = "[0-9]+"
    filterset_fields = ["lesson", "is_published"]
    search_fields = ["title"]
    ordering_fields = ["created_at", "id"]
    ordering = ["-created_at", "-id"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsTeacherOrAdmin()]
        return super().get_permissions()

    def get_queryset(self):
        return (
            QuizService.get_quizzes_by_lesson(self.request.query_params.get("lesson"))
            if self.request.query_params.get("lesson")
            else Quiz.objects.all()
        )

    def get_serializer_class(self):
        if self.action == "list":
            return QuizListSerializer
        if self.action == "retrieve":
            return QuizDetailSerializer
        return QuizWriteSerializer

    @extend_schema(
        summary="Пройти тест",
        description="Студент надсилає відповіді; сервер рахує бали.",
        request=SubmitAttemptSerializer,
        responses={
            201: QuizAttemptSerializer,
            401: OpenApiResponse(description="Не автентифіковано."),
            404: OpenApiResponse(description="Тест не знайдено."),
            409: OpenApiResponse(description="Вичерпано спроби."),
            422: OpenApiResponse(description="Тест не опубліковано."),
        },
    )
    @action(detail=True, methods=["post"])
    def submit_attempt(self, request, pk=None):
        """POST /api/quizzes/{id}/submit_attempt/"""
        serializer = SubmitAttemptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            attempt = QuizService.submit_attempt(
                request.user.id, int(pk), serializer.validated_data["answers"]
            )
        except QuizNotFoundError as exc:
            return Response(
                {"detail": str(exc.detail)}, status=status.HTTP_404_NOT_FOUND
            )
        except QuizNotPublishedError as exc:
            return Response(
                {"detail": str(exc.detail)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except AttemptsExhaustedError as exc:
            return Response(
                {"detail": str(exc.detail)}, status=status.HTTP_409_CONFLICT
            )
        return Response(
            QuizAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED
        )
