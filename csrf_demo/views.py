"""Демо CSRF: вразливий vs захищений POST із cookie-сесією.

Практична №19. Запускається лише при DEBUG=True.
"""

from django.contrib.auth import login
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt, csrf_protect

from users.models import User

# Лічильник у пам'яті (аналог DemoRegistrations у PDF)
_registrations: dict[str, int] = {}


def _register(user_id: str) -> int:
    _registrations[user_id] = _registrations.get(user_id, 0) + 1
    return _registrations[user_id]


def _count(user_id: str) -> int:
    return _registrations.get(user_id, 0)


def _login_demo_user(request):
    """Автоматично логінить демо-користувача (для локального демо)."""
    if not request.user.is_authenticated:
        user, _ = User.objects.get_or_create(
            username="csrf_demo_user",
            defaults={"email": "csrf_demo@example.com", "role": "student"},
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return request.user


def form_view(request):
    """GET /csrf-demo/ — форма з CSRF-токеном (безпечна)."""
    user = _login_demo_user(request)
    return render(
        request,
        "csrf_demo/form.html",
        {"count": _count(str(user.id)), "user": user},
    )


@csrf_exempt
def unsafe_register(request):
    """POST /csrf-demo/unsafe/register/ — ВРАЗЛИВИЙ (без CSRF-перевірки)."""
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)
    user = _login_demo_user(request)
    new_count = _register(str(user.id))
    return HttpResponse(
        f"UNSAFE: registration created. count={new_count}",
        content_type="text/plain",
    )


@csrf_protect
def safe_register(request):
    """POST /csrf-demo/safe/register/ — ЗАХИЩЕНИЙ (перевірка CSRF-токена)."""
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)
    user = _login_demo_user(request)
    new_count = _register(str(user.id))
    return HttpResponse(
        f"SAFE: registration created. count={new_count}",
        content_type="text/plain",
    )


def attacker_view(request):
    """GET /csrf-demo/attacker/ — стороння сторінка з формами."""
    return render(request, "csrf_demo/attacker.html")


def reset_view(request):
    """GET /csrf-demo/reset/ — скинути лічильник (для тестів)."""
    _registrations.clear()
    return HttpResponse("reset", content_type="text/plain")
