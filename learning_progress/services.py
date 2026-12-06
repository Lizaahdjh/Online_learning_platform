from django.utils import timezone

from .repositories import LessonProgressRepository


class LessonProgressService:
    @staticmethod
    def get_student_progress(student_id):
        return LessonProgressRepository.get_by_student(student_id)

    @staticmethod
    def mark_lesson_completed(student_id, lesson_id):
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
