from .models import Lesson, LessonMaterial


class LessonRepository:
    @staticmethod
    def list_queryset():
        # FK course віддається як id — додатковий JOIN не потрібен
        return Lesson.objects.all()

    @staticmethod
    def detail_queryset():
        return Lesson.objects.prefetch_related("materials")

    @staticmethod
    def get_by_course(course_id):
        return Lesson.objects.filter(course_id=course_id).order_by("order", "id")

    @staticmethod
    def get_published_by_course(course_id):
        return Lesson.objects.filter(
            course_id=course_id,
            is_published=True,
        ).order_by("order", "id")

    @staticmethod
    def get_by_id(lesson_id):
        return Lesson.objects.filter(id=lesson_id).first()

    @staticmethod
    def create(data):
        return Lesson.objects.create(**data)

    @staticmethod
    def update(lesson, data):
        for field, value in data.items():
            setattr(lesson, field, value)
        lesson.save()
        return lesson

    @staticmethod
    def delete(lesson):
        lesson.delete()


class LessonMaterialRepository:
    @staticmethod
    def get_by_lesson(lesson_id):
        return LessonMaterial.objects.filter(lesson_id=lesson_id)

    @staticmethod
    def create(data):
        return LessonMaterial.objects.create(**data)
