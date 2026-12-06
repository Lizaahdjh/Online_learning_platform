from django.db.models import Count

from .models import Category, Course


class CategoryRepository:
    @staticmethod
    def get_all():
        return Category.objects.all()

    @staticmethod
    def get_by_id(category_id):
        return Category.objects.filter(id=category_id).first()

    @staticmethod
    def get_by_slug(slug):
        return Category.objects.filter(slug=slug).first()

    @staticmethod
    def create(data):
        return Category.objects.create(**data)


class CourseRepository:
    @staticmethod
    def list_queryset():
        """Для списку: JOIN категорії/викладача + кількість уроків одним запитом."""
        return Course.objects.select_related("category", "teacher").annotate(
            lessons_count=Count("lessons")
        )

    @staticmethod
    def detail_queryset():
        """Для картки курсу: + уроки одним додатковим запитом (prefetch)."""
        return CourseRepository.list_queryset().prefetch_related("lessons")

    @staticmethod
    def get_all():
        return Course.objects.select_related("category", "teacher").all()

    @staticmethod
    def get_published():
        return Course.objects.select_related("category", "teacher").filter(
            status=Course.Status.PUBLISHED
        )

    @staticmethod
    def get_by_id(course_id):
        return (
            Course.objects.select_related("category", "teacher")
            .filter(id=course_id)
            .first()
        )

    @staticmethod
    def get_by_slug(slug):
        return (
            Course.objects.select_related("category", "teacher")
            .filter(slug=slug)
            .first()
        )

    @staticmethod
    def get_by_teacher(teacher_id):
        return Course.objects.select_related("category", "teacher").filter(
            teacher_id=teacher_id
        )

    @staticmethod
    def has_lessons(course):
        return course.lessons.exists()

    @staticmethod
    def has_enrollments(course):
        return course.enrollments.exists()

    @staticmethod
    def create(data):
        return Course.objects.create(**data)

    @staticmethod
    def update(course, data):
        for field, value in data.items():
            setattr(course, field, value)
        course.save()
        return course

    @staticmethod
    def delete(course):
        course.delete()
