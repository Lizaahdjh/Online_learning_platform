from rest_framework import serializers

from .models import Lesson, LessonMaterial


class LessonMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonMaterial
        fields = ["id", "title", "file", "uploaded_at"]
        read_only_fields = ["id", "uploaded_at"]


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

    def validate_order(self, value):
        if value < 0:
            raise serializers.ValidationError("Порядок не може бути від’ємним.")
        return value
