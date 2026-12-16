from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "admin", "Адміністратор"
        TEACHER = "teacher", "Викладач"
        STUDENT = "student", "Студент"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.STUDENT,
        verbose_name="Роль користувача",
    )

    phone = models.CharField(max_length=20, blank=True, verbose_name="Номер телефону")

    avatar = models.ImageField(
        upload_to="avatars/", blank=True, null=True, verbose_name="Фото профілю"
    )

    google_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        verbose_name="Google ID",
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата реєстрації")

    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата оновлення")

    class Meta:
        verbose_name = "Користувач"
        verbose_name_plural = "Користувачі"
        ordering = ("-date_joined",)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
