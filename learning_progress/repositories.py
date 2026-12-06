from .models import LessonProgress


class LessonProgressRepository:
    @staticmethod
    def get_by_student(student_id):
        return LessonProgress.objects.select_related("lesson", "student").filter(
            student_id=student_id
        )

    @staticmethod
    def get_by_student_and_lesson(student_id, lesson_id):
        return LessonProgress.objects.filter(
            student_id=student_id, lesson_id=lesson_id
        ).first()

    @staticmethod
    def get_by_student_and_course(student_id, course_id):
        return LessonProgress.objects.select_related("lesson").filter(
            student_id=student_id,
            lesson__course_id=course_id,
        )

    @staticmethod
    def create(data):
        return LessonProgress.objects.create(**data)

    @staticmethod
    def update(progress, data):
        for field, value in data.items():
            setattr(progress, field, value)
        progress.save()
        return progress
