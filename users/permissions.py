from rest_framework import permissions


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
