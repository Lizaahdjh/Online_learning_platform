from django.conf import settings
from django.db import models


class LessonProgress(models.Model):

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lesson_progress",
        verbose_name="Студент",
    )

    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.CASCADE,
        related_name="progress_records",
        verbose_name="Урок",
    )

    is_completed = models.BooleanField(default=False, verbose_name="Завершено")

    completed_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Дата завершення"
    )

    class Meta:
        verbose_name = "Прогрес уроку"
        verbose_name_plural = "Прогрес уроків"
        ordering = ("-completed_at",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("student", "lesson"), name="unique_student_lesson_progress"
            )
        ]

    def __str__(self):
        return f"{self.student.username} — {self.lesson.title}"
