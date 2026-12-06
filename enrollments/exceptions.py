from config.exceptions import ConflictException, DomainValidationException


class AlreadyEnrolledError(ConflictException):
    """Студент уже записаний на курс."""


class CourseNotPublishedError(DomainValidationException):
    """Записатися можна лише на опублікований курс."""


class NotAStudentError(DomainValidationException):
    """Записувати на курс можна лише студентів."""


class StudentNotFoundError(ConflictException):  # або NotFoundException
    """Користувача не знайдено."""


class EnrollmentNotFoundError(ConflictException):  # або NotFoundException
    """Запис не знайдено."""
