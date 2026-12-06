from config.exceptions import (
    ConflictException,
    DomainValidationException,
    NotFoundException,
    UnprocessableException,
)


class CourseNotFoundError(NotFoundException):
    """Курс не знайдено."""


class CategoryNotFoundError(NotFoundException):
    """Категорію не знайдено."""


class CourseAlreadyPublishedError(ConflictException):
    """Курс уже опубліковано."""


class CourseHasNoLessonsError(UnprocessableException):
    """Не можна опублікувати курс без уроків."""


class CourseHasEnrollmentsError(ConflictException):
    """Курс має записи студентів — видалення заблоковано."""


class InvalidCourseDataError(DomainValidationException):
    """Некоректні дані курсу."""


class InvalidTeacherError(DomainValidationException):
    """Викладачем курсу може бути лише користувач з роллю teacher/admin."""
