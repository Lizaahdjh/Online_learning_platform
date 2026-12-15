from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Question, Quiz, QuizAttempt


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ["id", "text", "options", "points", "order"]
        read_only_fields = ["id"]


class QuizListSerializer(serializers.ModelSerializer):
    lesson_title = serializers.CharField(source="lesson.title", read_only=True)
    questions_count = serializers.IntegerField(source="questions.count", read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id",
            "lesson",
            "lesson_title",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "max_attempts",
            "is_published",
            "questions_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class QuizDetailSerializer(QuizListSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta(QuizListSerializer.Meta):
        fields = QuizListSerializer.Meta.fields + ["questions"]


class QuizWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = [
            "lesson",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "max_attempts",
            "is_published",
        ]


class QuizAttemptSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    percentage = serializers.SerializerMethodField()

    class Meta:
        model = QuizAttempt
        fields = [
            "id",
            "quiz",
            "quiz_title",
            "answers",
            "score",
            "max_score",
            "passed",
            "percentage",
            "started_at",
            "completed_at",
        ]
        read_only_fields = [
            "id",
            "score",
            "max_score",
            "passed",
            "percentage",
            "started_at",
            "completed_at",
        ]

    @extend_schema_field(serializers.FloatField)
    def get_percentage(self, obj) -> float:
        return obj.percentage


class SubmitAttemptSerializer(serializers.Serializer):
    answers = serializers.DictField(child=serializers.CharField(), allow_empty=True)
