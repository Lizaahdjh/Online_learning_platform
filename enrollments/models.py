from django.conf import settings
from django.db import models


class Enrollment(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active", "Активний"
        COMPLETED = "completed", "Завершений"
        CANCELLED = "cancelled", "Скасований"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Студент",
    )

    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Курс",
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="Статус запису",
    )

    enrolled_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата запису")

    completed_at = models.DateTimeField(
        blank=True, null=True, verbose_name="Дата завершення"
    )

    class Meta:
        verbose_name = "Запис на курс"
        verbose_name_plural = "Записи на курси"
        ordering = ("-enrolled_at",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("student", "course"), name="unique_student_course"
            )
        ]

    def __str__(self):
        return f"{self.student.username} — {self.course.title}"
