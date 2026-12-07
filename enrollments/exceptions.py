from config.exceptions import (
    ConflictException,
    NotFoundException,
    UnprocessableException,
)


class AlreadyEnrolledError(ConflictException):
    """Студент уже записаний на курс."""


class CourseNotPublishedError(UnprocessableException):
    """Записатися можна лише на опублікований курс."""


class NotAStudentError(UnprocessableException):
    """Записувати на курс можна лише студентів."""


class StudentNotFoundError(NotFoundException):
    """Користувача не знайдено."""


class EnrollmentNotFoundError(NotFoundException):
    """Запис не знайдено."""
