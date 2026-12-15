from django.utils import timezone

from enrollments.models import Enrollment
from enrollments.repositories import EnrollmentRepository
from lessons.models import Lesson

from .repositories import LessonProgressRepository


class LessonProgressService:
    @staticmethod
    def get_student_progress(student_id):
        return LessonProgressRepository.get_by_student(student_id)

    @staticmethod
    def mark_lesson_completed(student_id, lesson_id):
        lesson = Lesson.objects.filter(pk=lesson_id).first()
        if lesson:
            enrollment = EnrollmentRepository.get_student_course(
                student_id, lesson.course_id
            )
            if not enrollment or enrollment.status != Enrollment.Status.ACTIVE:
                raise PermissionError("Ви не записані на курс цього уроку.")
        progress = LessonProgressRepository.get_by_student_and_lesson(
            student_id, lesson_id
        )
        if progress:
            if progress.is_completed:
                return progress
            return LessonProgressRepository.update(
                progress,
                {"is_completed": True, "completed_at": timezone.now()},
            )
        return LessonProgressRepository.create(
            {
                "student_id": student_id,
                "lesson_id": lesson_id,
                "is_completed": True,
                "completed_at": timezone.now(),
            }
        )

    @staticmethod
    def calculate_course_progress(student_id, course_id, total_lessons):
        if total_lessons == 0:
            return 0.0
        completed = (
            LessonProgressRepository.get_by_student_and_course(student_id, course_id)
            .filter(is_completed=True)
            .count()
        )
        return round(completed / total_lessons * 100, 2)
