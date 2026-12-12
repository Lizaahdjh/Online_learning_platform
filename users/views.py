from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from users.serializers import (
    LoginRequestSerializer,
    RegisterRequestSerializer,
    UserSerializer,
)
from users.services import AuthService, InvalidCredentialsError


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


@api_view(["POST"])
def login(request):
    """POST /auth/login — перевірка email+password."""
    serializer = LoginRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        user = AuthService.login(
            serializer.validated_data["email"],
            serializer.validated_data["password"],
        )
    except InvalidCredentialsError:
        return Response(
            {
                "type": "about:blank",
                "title": "Invalid credentials",
                "status": 401,
                "detail": "Invalid email or password.",
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )
    return Response(UserSerializer(user).data)
