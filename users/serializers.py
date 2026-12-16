from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from config.validators import no_control_characters
from users.authorities import authorities_for_user
from users.services import AuthService, InvalidCredentialsError
from users.validators import validate_password_strength

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Безпечний профіль: без password/hash."""

    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "role",
            "roles",
        ]
        read_only_fields = ["id", "role", "roles"]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_roles(self, obj) -> list[str]:
        return [obj.role]



class RegisterRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=320)

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    firstName = serializers.CharField(
        max_length=100,
        source="first_name",
        validators=[no_control_characters],
    )

    lastName = serializers.CharField(
        max_length=100,
        source="last_name",
        validators=[no_control_characters],
    )

    def validate_email(self, value):
        value = value.strip().lower()
        no_control_characters(value)
        return value

    def validate_firstName(self, value):
        v = value.strip()
        if not v:
            raise serializers.ValidationError("Ім'я обов'язкове.")
        return v

    def validate_lastName(self, value):
        v = value.strip()
        if not v:
            raise serializers.ValidationError("Прізвище обов'язкове.")
        return v

    def validate_password(self, value):
        """Перевірка складності пароля без обрізання пробілів."""
        validate_password_strength(value)
        return value

class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=320)
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()


class CustomTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            user = AuthService.login(
                attrs["email"],
                attrs["password"],
            )
        except InvalidCredentialsError:
            raise serializers.ValidationError("Invalid email or password.") from None

        refresh = RefreshToken.for_user(user)

        refresh["email"] = user.email
        refresh["role"] = user.role
        refresh["authority"] = sorted(authorities_for_user(user))
        refresh["first_name"] = user.first_name
        refresh["last_name"] = user.last_name
        refresh["sub"] = str(user.id)

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserSerializer(user).data,
        }
