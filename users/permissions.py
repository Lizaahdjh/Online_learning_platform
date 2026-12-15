from rest_framework import permissions
from rest_framework.permissions import BasePermission

from .authorities import Authority


class IsAdmin(permissions.BasePermission):
    """Дозволяє доступ лише адміністраторам."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "admin"


class IsTeacherOrAdmin(permissions.BasePermission):
    """Дозволяє створювати/редагувати лише викладачам та адміністраторам."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.role in ["teacher", "admin"]


class IsOwnerTeacherOrAdmin(permissions.BasePermission):
    """
    Дозволяє редагувати/видаляти об'єкт лише його власнику (викладачу)
    або адміністратору. Для читання (GET) — дозволено всім.
    """

    def has_object_permission(self, request, view, obj):
        # Читання дозволено всім (безпечні методи)
        if request.method in permissions.SAFE_METHODS:
            return True

        # Адміністратор може все
        if request.user.is_authenticated and request.user.role == "admin":
            return True

        # Викладач може редагувати лише те, що належить йому
        if request.user.is_authenticated and request.user.role == "teacher":
            # Перевіряємо, чи є поле teacher у об'єкта (для Course)
            if hasattr(obj, "teacher"):
                return obj.teacher == request.user
            # Якщо об'єкт — Lesson, перевіряємо через курс
            if hasattr(obj, "course"):
                return obj.course.teacher == request.user

        return False


class IsStudent(permissions.BasePermission):
    """Дозволяє доступ лише студентам."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "student"


class CoursePermission(permissions.BasePermission):
    """Контролює права доступу до курсів."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return request.user.is_authenticated and request.user.role in [
            "teacher",
            "admin",
        ]

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        if not request.user.is_authenticated:
            return False

        if request.user.role == "admin":
            return True

        if request.user.role == "teacher":
            return obj.teacher_id == request.user.id

        return False


class IsLessonOwnerTeacherOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return request.user.is_authenticated and request.user.role in [
            "teacher",
            "admin",
        ]

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        if not request.user.is_authenticated:
            return False

        if request.user.role == "admin":
            return True

        if request.user.role != "teacher":
            return False

        if hasattr(obj, "course"):
            return obj.course.teacher_id == request.user.id

        if hasattr(obj, "lesson"):
            return obj.lesson.course.teacher_id == request.user.id

        return False


class HasAuthority(BasePermission):
    """Policy-перевірка: у JWT має бути хоча б один із `required` дозволів."""

    required: tuple[str, ...] = ()
    message = "Недостатньо прав для виконання дії."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        claims = set((request.auth or {}).get("authority", []) or [])
        return any(a in claims for a in self.required)


class CanCreateCourse(HasAuthority):
    required = (Authority.COURSES_CREATE,)


class CanUpdateCourse(HasAuthority):
    required = (Authority.COURSES_UPDATE_OWN, Authority.COURSES_UPDATE_ANY)


class CanDeleteCourse(HasAuthority):
    required = (Authority.COURSES_DELETE_OWN, Authority.COURSES_DELETE_ANY)


class CanCreateLesson(HasAuthority):
    required = (Authority.LESSONS_CREATE,)


class CanUpdateLesson(HasAuthority):
    required = (Authority.LESSONS_UPDATE_OWN, Authority.LESSONS_UPDATE_ANY)


class CanDeleteLesson(HasAuthority):
    required = (Authority.LESSONS_DELETE_OWN, Authority.LESSONS_DELETE_ANY)


class CanCreateEnrollment(HasAuthority):
    required = (Authority.ENROLLMENTS_CREATE_OWN,)


class CanReadOwnEnrollments(HasAuthority):
    required = (Authority.ENROLLMENTS_READ_OWN, Authority.ENROLLMENTS_READ_ANY)


class CanManageTeacher(HasAuthority):
    required = (Authority.USERS_MANAGE_TEACHER,)


class EnrollmentPermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        role = request.user.role
        action = getattr(view, "action", None)
        if action in ("metadata", "enroll_in_course", "list", "retrieve"):
            return role in ("student", "teacher", "admin")
        if action in ("create", "update", "partial_update", "destroy"):
            return role in ("admin", "teacher")  # ← teacher теж
        return False

    def has_object_permission(self, request, view, obj):
        if request.user.role == "admin":
            return True

        if request.method in permissions.SAFE_METHODS:
            if request.user.role == "student":
                return obj.student_id == request.user.id

            if request.user.role == "teacher":
                return obj.course.teacher_id == request.user.id

        return False
