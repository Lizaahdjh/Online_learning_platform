import pytest

from lessons.models import Lesson

from .services import LessonProgressService

pytestmark = pytest.mark.django_db


class TestLessonProgress:
    def test_mark_completed_is_idempotent(self, make_course, student):
        lesson = Lesson.objects.create(course=make_course(), title="L")
        first = LessonProgressService.mark_lesson_completed(student.id, lesson.id)
        second = LessonProgressService.mark_lesson_completed(student.id, lesson.id)
        assert first.pk == second.pk
        assert second.is_completed is True

    def test_course_progress_percentage(self, make_course, student):
        course = make_course()
        lessons = [
            Lesson.objects.create(course=course, title=f"L{i}") for i in range(4)
        ]
        LessonProgressService.mark_lesson_completed(student.id, lessons[0].id)
        assert (
            LessonProgressService.calculate_course_progress(
                student.id, course.id, total_lessons=4
            )
            == 25.0
        )

    def test_course_without_lessons_has_zero_progress(self, make_course, student):
        course = make_course()
        assert (
            LessonProgressService.calculate_course_progress(
                student.id, course.id, total_lessons=0
            )
            == 0.0
        )
