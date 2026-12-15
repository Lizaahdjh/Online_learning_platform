from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from courses.models import Course
from lessons.repositories import LessonRepository
from lessons.services import LessonService

from .serializers import CourseProgressSerializer, LessonProgressSerializer
from .services import LessonProgressService


class LessonProgressViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonProgressSerializer  # ← додати

    @extend_schema(
        summary="Прогрес студента за уроком",
        responses={200: LessonProgressSerializer(many=True)},
    )
    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        qs = LessonProgressService.get_student_progress(request.user.id)
        return Response(LessonProgressSerializer(qs, many=True).data)

    @extend_schema(
        summary="Позначити урок завершеним",
        description="Ідемпотентно: повторний виклик не змінює запис.",
        responses={
            200: LessonProgressSerializer,
            404: OpenApiResponse(description="Урок не знайдено."),
        },
    )
    @action(
        detail=False,
        methods=["post"],
        url_path=r"lessons/(?P<lesson_id>[0-9]+)/complete",
        url_name="complete-lesson",
    )
    def complete_lesson(self, request, lesson_id=None):
        try:
            lesson = LessonService.get_lesson(int(lesson_id))
        except Exception:
            return Response(
                {"detail": "Урок не знайдено."}, status=status.HTTP_404_NOT_FOUND
            )
        progress = LessonProgressService.mark_lesson_completed(
            request.user.id, lesson.id
        )
        return Response(LessonProgressSerializer(progress).data)

    @extend_schema(
        summary="Прогрес студента за курсом",
        responses={200: CourseProgressSerializer},
    )
    @action(
        detail=False,
        methods=["get"],
        url_path=r"courses/(?P<course_id>[0-9]+)",
        url_name="course-progress",
    )
    def course_progress(self, request, course_id=None):
        try:
            course = Course.objects.get(pk=int(course_id))
        except Course.DoesNotExist:
            return Response(
                {"detail": "Курс не знайдено."}, status=status.HTTP_404_NOT_FOUND
            )
        total = LessonRepository.get_by_course(course.id).count()
        percent = LessonProgressService.calculate_course_progress(
            request.user.id, course.id, total
        )
        completed = (
            LessonProgressService.get_student_progress(request.user.id)
            .filter(lesson__course_id=course.id, is_completed=True)
            .count()
        )
        return Response(
            {
                "course_id": course.id,
                "total_lessons": total,
                "completed_lessons": completed,
                "progress_percent": percent,
            }
        )
