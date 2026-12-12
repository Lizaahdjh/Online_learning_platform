import logging

from config.geocoding import geocode_address
from users.models import User

from .exceptions import (
    CategoryNotFoundError,
    CourseAlreadyPublishedError,
    CourseHasEnrollmentsError,
    CourseHasNoLessonsError,
    CourseNotFoundError,
    InvalidCourseDataError,
    InvalidTeacherError,
)
from .models import Course
from .repositories import CategoryRepository, CourseRepository

logger = logging.getLogger(__name__)

TEACHING_ROLES = (User.Role.TEACHER, User.Role.ADMIN)


class CategoryService:
    @staticmethod
    def get_categories():
        return CategoryRepository.get_all()

    @staticmethod
    def get_category(category_id):
        category = CategoryRepository.get_by_id(category_id)
        if not category:
            raise CategoryNotFoundError(f"Категорію з id={category_id} не знайдено.")
        return category

    @staticmethod
    def create_category(data):
        if not data.get("name"):
            raise InvalidCourseDataError("Назва категорії обов'язкова.")
        return CategoryRepository.create(data)


class CourseService:
    @staticmethod
    def get_queryset(detail=False):
        if detail:
            return CourseRepository.detail_queryset()
        return CourseRepository.list_queryset()

    @staticmethod
    def get_courses():
        return CourseRepository.get_all()

    @staticmethod
    def get_published_courses():
        return CourseRepository.get_published()

    @staticmethod
    def get_course(course_id):
        course = CourseRepository.get_by_id(course_id)
        if not course:
            raise CourseNotFoundError(f"Курс з id={course_id} не знайдено.")
        return course

    @staticmethod
    def get_course_by_slug(slug):
        course = CourseRepository.get_by_slug(slug)
        if not course:
            raise CourseNotFoundError(f"Курс зі slug={slug} не знайдено.")
        return course

    @staticmethod
    def _ensure_teacher(teacher):
        if teacher.role not in TEACHING_ROLES:
            raise InvalidTeacherError(
                "Викладачем курсу може бути лише користувач з роллю "
                "'teacher' або 'admin'."
            )

    @staticmethod
    def _resolve_coordinates(location: str):
        """Геокодує location. Повертає (latitude, longitude)."""
        if not location or not location.strip():
            return None, None
        coordinates = geocode_address(location)
        if coordinates:
            return coordinates.latitude, coordinates.longitude
        return None, None

    @staticmethod
    def create_course(data):
        logger.info("Creating course: %s", data.get("title"))
        if not data.get("title"):
            raise InvalidCourseDataError("Назва курсу обов'язкова.")
        if not data.get("category"):
            raise InvalidCourseDataError("Категорія обов'язкова.")
        if not data.get("teacher"):
            raise InvalidCourseDataError("Викладач обов'язковий.")
        if data.get("price", 0) < 0:
            raise InvalidCourseDataError("Вартість не може бути від'ємною.")
        CourseService._ensure_teacher(data["teacher"])

        latitude, longitude = CourseService._resolve_coordinates(
            data.get("location", "")
        )
        data["latitude"] = latitude
        data["longitude"] = longitude

        return CourseRepository.create(data)

    @staticmethod
    def update_course(course, data):
        if "teacher" in data:
            CourseService._ensure_teacher(data["teacher"])

        # Якщо location змінилася — геокодуємо заново
        if "location" in data and data["location"] != course.location:
            latitude, longitude = CourseService._resolve_coordinates(data["location"])
            data["latitude"] = latitude
            data["longitude"] = longitude

        return CourseRepository.update(course, data)

    @staticmethod
    def delete_course(course):
        if CourseRepository.has_enrollments(course):
            raise CourseHasEnrollmentsError(
                "Не можна видалити курс, на який є записи студентів."
            )
        CourseRepository.delete(course)

    @staticmethod
    def publish_course(course_id):
        course = CourseRepository.get_by_id(course_id)
        if not course:
            raise CourseNotFoundError(f"Курс з id={course_id} не знайдено.")
        if course.status == Course.Status.PUBLISHED:
            raise CourseAlreadyPublishedError("Курс уже опубліковано.")
        if not CourseRepository.has_lessons(course):
            raise CourseHasNoLessonsError("Не можна опублікувати курс без уроків.")
        return CourseRepository.update(course, {"status": Course.Status.PUBLISHED})
