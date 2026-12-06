from rest_framework import serializers

from .models import Enrollment


class EnrollmentListSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.username", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "student_name",
            "course",
            "course_title",
            "status",
            "enrolled_at",
            "completed_at",
        ]
        read_only_fields = ["id", "enrolled_at", "completed_at"]


class EnrollmentCreateSerializer(serializers.ModelSerializer):
    """Створення: лише student + course. Бізнес-правила — в EnrollmentService."""

    class Meta:
        model = Enrollment
        fields = ["student", "course"]
        # Дублікат перевіряє сервіс (409), а не UniqueTogetherValidator (400)
        validators = []


class EnrollmentUpdateSerializer(serializers.ModelSerializer):
    """Оновлення: змінюватися може лише статус (студента й курс змінювати не можна)."""

    class Meta:
        model = Enrollment
        fields = ["status"]
