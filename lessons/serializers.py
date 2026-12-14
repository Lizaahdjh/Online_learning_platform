from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Lesson, LessonMaterial
from .validators import validate_lesson_material


class LessonMaterialSerializer(serializers.ModelSerializer):
    # Примусово вказуємо Swagger, що це бінарний файл
    file = serializers.FileField(validators=[validate_lesson_material])

    # Цей декоратор змушує drf-spectacular згенерувати type: string, format: binary
    @extend_schema_field(OpenApiTypes.BINARY)
    def get_file(self, obj):
        pass

    class Meta:
        model = LessonMaterial
        fields = ["id", "lesson", "title", "file", "uploaded_at"]
        read_only_fields = ["id", "uploaded_at"]

    def validate_lesson(self, value):
        request = self.context.get("request")

        if (
            request
            and request.user.is_authenticated
            and request.user.role == "teacher"
            and value.course.teacher_id != request.user.id
        ):
            raise serializers.ValidationError(
                "Ви можете завантажувати матеріали лише до власних курсів."
            )

        return value


class LessonListSerializer(serializers.ModelSerializer):
    lesson_type_display = serializers.CharField(
        source="get_lesson_type_display", read_only=True
    )

    class Meta:
        model = Lesson
        fields = [
            "id",
            "course",
            "title",
            "description",
            "lesson_type",
            "lesson_type_display",
            "order",
            "duration_minutes",
            "is_published",
            "created_at",
        ]
        read_only_fields = ["id", "course", "created_at"]


class LessonDetailSerializer(LessonListSerializer):
    materials = LessonMaterialSerializer(many=True, read_only=True)

    class Meta(LessonListSerializer.Meta):
        fields = LessonListSerializer.Meta.fields + [
            "content",
            "video_url",
            "materials",
        ]


class LessonWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = [
            "course",
            "title",
            "description",
            "lesson_type",
            "content",
            "video_url",
            "order",
            "duration_minutes",
            "is_published",
        ]

    def validate_course(self, value):
        request = self.context.get("request")

        if (
            request
            and request.user.is_authenticated
            and request.user.role == "teacher"
            and value.teacher_id != request.user.id
        ):
            raise serializers.ValidationError(
                "Ви можете створювати та редагувати уроки лише у власних курсах."
            )

        return value

    def validate_order(self, value):
        if value < 0:
            raise serializers.ValidationError("Порядок не може бути від’ємним.")
        return value
