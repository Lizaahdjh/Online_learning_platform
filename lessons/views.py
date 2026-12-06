from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from config.mixins import ReadAfterWriteMixin

from .serializers import (
    LessonDetailSerializer,
    LessonListSerializer,
    LessonWriteSerializer,
)
from .services import LessonService


class LessonViewSet(ReadAfterWriteMixin, viewsets.ModelViewSet):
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
