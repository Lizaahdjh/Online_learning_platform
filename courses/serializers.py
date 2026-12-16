from decimal import Decimal

from rest_framework import serializers

from config.validators import no_control_characters
from lessons.serializers import LessonListSerializer

from .models import Category, Course
from .validators import validate_course_cover


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "created_at"]
        read_only_fields = ["id", "slug", "created_at"]


class CourseListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    teacher_name = serializers.CharField(source="teacher.username", read_only=True)
    lessons_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "category",
            "category_name",
            "teacher",
            "teacher_name",
            "level",
            "price",
            "duration_hours",
            "status",
            "lessons_count",
            "location",
            "latitude",
            "longitude",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "latitude", "longitude", "created_at"]


class CourseDetailSerializer(CourseListSerializer):
    lessons = LessonListSerializer(many=True, read_only=True)

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + ["lessons"]


class CourseWriteSerializer(serializers.ModelSerializer):
    # Додаємо валідатор для обкладинки
    image = serializers.ImageField(
        validators=[validate_course_cover],
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Course
        fields = [
            "title",
            "description",
            "category",
            "teacher",
            "level",
            "price",
            "duration_hours",
            "status",
            "image",
            "location",
        ]
        read_only_fields = ["status"]

    def validate_title(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError(
                "Назва курсу має містити щонайменше 3 символи."
            )
        no_control_characters(value)
        return value

    def validate_description(self, value):
        no_control_characters(value, allow_line_breaks=True)  # ← дозволити \n
        return value.strip() if value else value

    def validate_location(self, value):
        no_control_characters(value)  # ← однорядкове
        return value.strip() if value else value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Вартість не може бути від'ємною.")
        return value

    def validate_duration_hours(self, value):
        if value > 1000:
            raise serializers.ValidationError(
                "Тривалість не може перевищувати 1000 годин."
            )
        return value

    def _effective(self, attrs, name, default):
        """Значення поля: з запиту, інакше з наявного курсу, інакше за замовчуванням.

        Без цього часткове оновлення (PATCH) не містить усіх полів,
        і перевірка кількох полів одночасно падала б із TypeError.
        """
        if name in attrs:
            return attrs[name]
        return getattr(self.instance, name, default)

    def validate(self, attrs):
        """Перевірка кількох полів (аналог IValidatableObject у C#)."""
        price = self._effective(attrs, "price", Decimal("0"))
        duration_hours = self._effective(attrs, "duration_hours", 0)
        level = self._effective(attrs, "level", Course.Level.BEGINNER)

        # Бізнес-правило: advanced-курс не може бути безкоштовним
        if level == Course.Level.ADVANCED and price == 0:
            raise serializers.ValidationError(
                {"price": ["Advanced-курс не може бути безкоштовним."]}
            )

        # Бізнес-правило: курс із тривалістю 0 не може бути платним
        if duration_hours == 0 and price > 0:
            raise serializers.ValidationError(
                {"duration_hours": ["Курс із тривалістю 0 не може бути платним."]}
            )

        return attrs
