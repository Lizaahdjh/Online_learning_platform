from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver


class Lesson(models.Model):
    class LessonType(models.TextChoices):
        TEXT = "text", "Текстовий урок"
        VIDEO = "video", "Відеоурок"

    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.CASCADE,
        related_name="lessons",
        verbose_name="Курс",
    )

    title = models.CharField(max_length=200, verbose_name="Назва уроку")

    description = models.TextField(blank=True, verbose_name="Опис уроку")

    lesson_type = models.CharField(
        max_length=10,
        choices=LessonType.choices,
        default=LessonType.TEXT,
        verbose_name="Тип уроку",
    )

    content = models.TextField(blank=True, verbose_name="Текст уроку")

    video_url = models.URLField(blank=True, verbose_name="Посилання на відео")

    order = models.PositiveIntegerField(default=0, verbose_name="Порядок уроку")

    duration_minutes = models.PositiveIntegerField(
        default=0, verbose_name="Тривалість у хвилинах"
    )

    is_published = models.BooleanField(default=False, verbose_name="Опублікований")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Урок"
        verbose_name_plural = "Уроки"
        ordering = ("order", "id")

    def __str__(self):
        return self.title


class LessonMaterial(models.Model):
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="materials", verbose_name="Урок"
    )

    title = models.CharField(max_length=200, verbose_name="Назва матеріалу")

    file = models.FileField(upload_to="lesson_materials/", verbose_name="Файл")

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Навчальний матеріал"
        verbose_name_plural = "Навчальні матеріали"

    def __str__(self):
        return self.title


@receiver(post_delete, sender=LessonMaterial)
def delete_file_on_delete(sender, instance, **kwargs):
    """Фізично видаляє файл з диска при видаленні запису з БД."""
    if instance.file:
        instance.file.delete(save=False)
