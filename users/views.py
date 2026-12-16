from django.http import JsonResponse
from django.shortcuts import redirect
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from social_django.views import complete as social_complete

from users.authorities import authorities_for_user
from users.permissions import IsAdmin
from users.serializers import (
    CustomTokenObtainPairSerializer,
    RegisterRequestSerializer,
    UserSerializer,
)
from users.services import AuthService, UserRoleService


class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK,
        )


@extend_schema(
    tags=["Authentication"],
    summary="Реєстрація користувача",
    description="Створює нового користувача з роллю student.",
    request=RegisterRequestSerializer,
    responses={
        201: UserSerializer,
        400: OpenApiResponse(description="Помилка валідації"),
        409: OpenApiResponse(description="Користувач уже існує"),
    },
)
@api_view(["POST"])
def register(request):
    """POST /auth/register — реєстрація з роллю student."""
    serializer = RegisterRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        user = AuthService.register(serializer.validated_data)
    except ValueError as exc:
        return Response(
            {
                "type": "about:blank",
                "title": "Конфлікт",
                "status": 409,
                "detail": str(exc),
            },
            status=status.HTTP_409_CONFLICT,
        )

    return Response(
        UserSerializer(user).data,
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    tags=["Authentication"],
    summary="Вихід із системи",
    description=(
        "Відкликає refresh token через blacklist. "
        "Ідемпотентний: повторний/чужий/невідомий → 204."
    ),
    request=inline_serializer(
        name="LogoutRequest",
        fields={"refresh": serializers.CharField()},
    ),
    responses={
        204: OpenApiResponse(description="Токен відкликано або вже недійсний"),
        401: OpenApiResponse(description="Необхідна автентифікація"),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    """POST /auth/logout — відкликає refresh token (blacklist), ідемпотентно 204."""
    raw = request.data.get("refresh")
    if not raw:
        return Response(status=status.HTTP_204_NO_CONTENT)
    try:
        token = RefreshToken(raw)
    except Exception:
        return Response(status=status.HTTP_204_NO_CONTENT)  # невалідний → 204
    # USER_ID_CLAIM = "sub" → читаємо sub
    if str(token.get("sub")) != str(request.user.id):
        return Response(status=status.HTTP_204_NO_CONTENT)  # чужий → 204, не чіпаємо
    try:
        token.blacklist()
    except Exception:
        pass  # уже відкликаний → 204
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    tags=["Authentication"],
    summary="Поточний користувач",
    description="Повертає інформацію про автентифікованого користувача.",
    responses={
        200: UserSerializer,
        401: OpenApiResponse(description="Необхідна автентифікація"),
    },
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    """GET /auth/me — поточний користувач (з JWT claims)."""
    return Response(UserSerializer(request.user).data)


@extend_schema(
    tags=["Users"],
    summary="Призначити або відкликати роль teacher",
    description=(
        "Дозволяє адміністратору призначити (PUT) або відкликати (DELETE) "
        "роль `teacher` для користувача."
    ),
    request=None,
    responses={
        204: None,
        400: OpenApiResponse(description="Керувати можна лише роллю teacher"),
        401: OpenApiResponse(description="Необхідна автентифікація"),
        403: OpenApiResponse(description="Доступно лише адміністраторам"),
        404: OpenApiResponse(description="Користувача не знайдено"),
    },
)
@api_view(["PUT", "DELETE"])
@permission_classes([IsAdmin])
def manage_teacher_role(request, user_id: int, role: str):
    """PUT/DELETE /users/{user_id}/roles/teacher/ — керування роллю teacher."""
    if role != "teacher":
        return Response(
            {
                "type": "about:blank",
                "title": "Помилка валідації",
                "status": 400,
                "detail": "Only teacher role can be managed through this API.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    UserRoleService.set_teacher(user_id, granted=(request.method == "PUT"))
    return Response(status=status.HTTP_204_NO_CONTENT)


# --- Google OAuth (Етап 7) ---


@extend_schema(
    tags=["Authentication"],
    summary="Початок Google OAuth",
    description=(
        "Перенаправляє браузер на сторінку входу Google " "(authorization code flow)."
    ),
    responses={
        302: OpenApiResponse(description="Redirect на Google"),
    },
)
@api_view(["GET"])
@permission_classes([])
def google_login(request):
    """GET /auth/google/login/ — початок Google OAuth (redirect на Google)."""
    return redirect("social:begin", backend="google-oauth2")


def google_complete(request, backend="google-oauth2"):
    """GET /auth/complete/google-oauth2/ — Google callback.

    Викликає social_django.views.complete; якщо вхід успішний і
    request.user автентифікований — повертає JSON із власним JWT
    замість redirect.
    """
    response = social_complete(request, backend)
    user = request.user
    if user and user.is_authenticated:
        refresh = RefreshToken.for_user(user)
        refresh["email"] = user.email
        refresh["role"] = user.role
        refresh["authority"] = sorted(authorities_for_user(user))
        return JsonResponse(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "role": user.role,
                    "google_id": getattr(user, "google_id", None),
                },
            },
            status=200,
        )
    return response
