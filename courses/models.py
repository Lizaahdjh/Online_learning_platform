from django.conf import settings
from django.db import models
from django.utils.text import slugify


def _unique_slug(model, value, max_length, pk=None):
    """slugify + суфікс -2, -3... щоб однакові назви не давали IntegrityError."""
    base = slugify(value, allow_unicode=True)[:max_length] or "item"
    queryset = model.objects.exclude(pk=pk) if pk else model.objects.all()
    candidate, counter = base, 2
    while queryset.filter(slug=candidate).exists():
        suffix = f"-{counter}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return candidate


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Назва категорії")
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name="Опис категорії")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ("name",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(Category, self.name, 120, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Course(models.Model):
    class Level(models.TextChoices):
        BEGINNER = "beginner", "Початковий"
        INTERMEDIATE = "intermediate", "Середній"
        ADVANCED = "advanced", "Просунутий"

    class Status(models.TextChoices):
        DRAFT = "draft", "Чернетка"
        PUBLISHED = "published", "Опублікований"
        ARCHIVED = "archived", "Архівний"

    title = models.CharField(max_length=200, verbose_name="Назва курсу")
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(verbose_name="Опис курсу")
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="courses",
        verbose_name="Категорія",
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="teaching_courses",
        verbose_name="Викладач",
    )
    image = models.ImageField(
        upload_to="courses/", blank=True, null=True, verbose_name="Обкладинка курсу"
    )
    level = models.CharField(
        max_length=20,
        choices=Level.choices,
        default=Level.BEGINNER,
        verbose_name="Рівень складності",
    )
    price = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, verbose_name="Вартість"
    )
    duration_hours = models.PositiveIntegerField(
        default=0, verbose_name="Тривалість у годинах"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="Статус",
    )

    # === Геокодування (Практична 10) ===
    location = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Місце проведення",
    )
    latitude = models.FloatField(null=True, blank=True, verbose_name="Широта")
    longitude = models.FloatField(null=True, blank=True, verbose_name="Довгота")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Курс"
        verbose_name_plural = "Курси"
        ordering = ("-created_at",)
        indexes = [
            # Існуючі індекси
            models.Index(fields=["status", "price"], name="course_status_price_idx"),
            models.Index(
                fields=["teacher", "status"], name="course_teacher_status_idx"
            ),
            # Новий: для запиту WHERE status + ORDER BY created_at DESC, id DESC
            models.Index(
                fields=["status", "created_at", "id"],
                name="course_status_created_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(Course, self.title, 220, self.pk)
        super().save(*args, **kwargs)

    def is_online(self):
        """Курс вважається онлайн, якщо не вказано location."""
        return not self.location

    def __str__(self):
        return self.title
