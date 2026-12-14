from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from users.serializers import (
    CustomTokenObtainPairSerializer,
    RegisterRequestSerializer,
    UserSerializer,
)
from users.services import AuthService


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
    description="Відкликає refresh token через blacklist.",
    request=inline_serializer(
        name="LogoutRequest",
        fields={
            "refresh": serializers.CharField(),
        },
    ),
    responses={
        205: OpenApiResponse(description="Токен успішно відкликано"),
        400: OpenApiResponse(description="Недійсний refresh token"),
        401: OpenApiResponse(description="Необхідна автентифікація"),
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    """POST /auth/logout — відкликає refresh token (blacklist)."""
    try:
        refresh_token = request.data["refresh"]
        token = RefreshToken(refresh_token)
        token.blacklist()
    except Exception:
        return Response(
            {"detail": "Invalid refresh token."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(status=status.HTTP_205_RESET_CONTENT)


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
