from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from config.mixins import ReadAfterWriteMixin

from .filters import CourseFilter
from .serializers import (
    CourseDetailSerializer,
    CourseListSerializer,
    CourseWriteSerializer,
)
from .services import CourseService


class CourseViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
    """
    CRUD для курсів. Контролер лише приймає/віддає HTTP:
    запити до БД — у CourseRepository, бізнес-правила — у CourseService.
    - list: select_related + Count (2 запити: COUNT + сторінка);
    - retrieve: + prefetch уроків (2 запити);
    - create/update/destroy: окремий write-серіалізатор.
    """

    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_value_regex = "[0-9]+"
    filterset_class = CourseFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "price", "duration_hours", "title"]
    ordering = ["-created_at", "-id"]
    read_serializer_class = CourseDetailSerializer

    def get_queryset(self):
        return CourseService.get_queryset(detail=self.action == "retrieve")

    def get_read_queryset(self):
        return CourseService.get_queryset(detail=True)

    def get_serializer_class(self):
        if self.action == "list":
            return CourseListSerializer
        if self.action == "retrieve":
            return CourseDetailSerializer
        return CourseWriteSerializer

    def perform_create(self, serializer):
        serializer.instance = CourseService.create_course(serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = CourseService.update_course(
            serializer.instance, serializer.validated_data
        )

    def perform_destroy(self, instance):
        CourseService.delete_course(instance)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        """POST /api/courses/{id}/publish/ — опублікувати курс (потрібен ≥1 урок)."""
        course = self.get_object()
        CourseService.publish_course(course.pk)
        fresh = self.get_read_queryset().get(pk=course.pk)
        return Response(self.get_read_serializer(fresh).data)
