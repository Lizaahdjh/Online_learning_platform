from django.contrib.auth import get_user_model
from rest_framework import serializers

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

    def get_roles(self, obj):
        return [obj.role]


class RegisterRequestSerializer(serializers.Serializer):
    """Реєстрація: email, password, firstName, lastName."""

    email = serializers.EmailField(max_length=320)
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password_strength],
    )
    firstName = serializers.CharField(max_length=100, source="first_name")
    lastName = serializers.CharField(max_length=100, source="last_name")

    def validate_email(self, value):
        return value.strip().lower()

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


class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=320)
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()
