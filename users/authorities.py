"""Каталог дозволів (аналог Authority enum у Практичній №17).

Роль — група обов'язків; дозвіл — конкретна дія.
Ефективні дозволи = об'єднання дозволів усіх ролей користувача.
"""

from __future__ import annotations


class Authority:
    # Курси
    COURSES_CREATE = "CoursesCreate"
    COURSES_UPDATE_OWN = "CoursesUpdateOwn"
    COURSES_UPDATE_ANY = "CoursesUpdateAny"
    COURSES_DELETE_OWN = "CoursesDeleteOwn"
    COURSES_DELETE_ANY = "CoursesDeleteAny"

    # Уроки / матеріали
    LESSONS_CREATE = "LessonsCreate"
    LESSONS_UPDATE_OWN = "LessonsUpdateOwn"
    LESSONS_UPDATE_ANY = "LessonsUpdateAny"
    LESSONS_DELETE_OWN = "LessonsDeleteOwn"
    LESSONS_DELETE_ANY = "LessonsDeleteAny"

    # Записи на курси
    ENROLLMENTS_CREATE_OWN = "EnrollmentsCreateOwn"
    ENROLLMENTS_READ_OWN = "EnrollmentsReadOwn"
    ENROLLMENTS_READ_ANY = "EnrollmentsReadAny"
    ENROLLMENTS_UPDATE_ANY = "EnrollmentsUpdateAny"

    # Користувачі
    USERS_MANAGE_TEACHER = "UsersManageTeacher"


ROLE_AUTHORITIES: dict[str, frozenset[str]] = {
    "student": frozenset(
        {
            Authority.ENROLLMENTS_CREATE_OWN,
            Authority.ENROLLMENTS_READ_OWN,
        }
    ),
    "teacher": frozenset(
        {
            Authority.COURSES_CREATE,
            Authority.COURSES_UPDATE_OWN,
            Authority.COURSES_DELETE_OWN,
            Authority.LESSONS_CREATE,
            Authority.LESSONS_UPDATE_OWN,
            Authority.LESSONS_DELETE_OWN,
            Authority.ENROLLMENTS_READ_OWN,
        }
    ),
    "admin": frozenset(
        {
            Authority.COURSES_CREATE,
            Authority.COURSES_UPDATE_OWN,
            Authority.COURSES_UPDATE_ANY,
            Authority.COURSES_DELETE_OWN,
            Authority.COURSES_DELETE_ANY,
            Authority.LESSONS_CREATE,
            Authority.LESSONS_UPDATE_OWN,
            Authority.LESSONS_UPDATE_ANY,
            Authority.LESSONS_DELETE_OWN,
            Authority.LESSONS_DELETE_ANY,
            Authority.ENROLLMENTS_CREATE_OWN,
            Authority.ENROLLMENTS_READ_OWN,
            Authority.ENROLLMENTS_READ_ANY,
            Authority.ENROLLMENTS_UPDATE_ANY,
            Authority.USERS_MANAGE_TEACHER,
        }
    ),
}


def effective_authorities(*roles: str) -> set[str]:
    """Об'єднання дозволів усіх ролей, без повторів."""
    result: set[str] = set()
    for role in roles:
        result.update(ROLE_AUTHORITIES.get(role, frozenset()))
    return result


def authorities_for_user(user) -> set[str]:
    """Ефективні дозволи користувача з його роллю."""
    role = getattr(user, "role", None)
    return effective_authorities(role) if role else set()
