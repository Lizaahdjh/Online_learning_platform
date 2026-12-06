from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Quiz(models.Model):
    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.CASCADE,
        related_name="quizzes",
        verbose_name="Урок",
    )

    title = models.CharField(max_length=200, verbose_name="Назва тесту")

    description = models.TextField(blank=True, verbose_name="Опис тесту")

    passing_score = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="Мінімальний відсоток для проходження",
    )

    time_limit_minutes = models.PositiveIntegerField(
        default=0, verbose_name="Час на проходження (хвилини)"
    )

    max_attempts = models.PositiveIntegerField(
        default=0, verbose_name="Максимальна кількість спроб (0 — без обмежень)"
    )

    is_published = models.BooleanField(default=False, verbose_name="Опублікований")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Тест"
        verbose_name_plural = "Тести"
        ordering = ("id",)

    def __str__(self):
        return self.title


class Question(models.Model):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="questions", verbose_name="Тест"
    )

    text = models.TextField(verbose_name="Текст запитання")

    options = models.JSONField(default=list, verbose_name="Варіанти відповідей")

    correct_answer = models.CharField(
        max_length=500, verbose_name="Правильна відповідь"
    )

    points = models.PositiveIntegerField(default=1, verbose_name="Кількість балів")

    order = models.PositiveIntegerField(default=0, verbose_name="Порядок запитання")

    class Meta:
        verbose_name = "Запитання"
        verbose_name_plural = "Запитання"
        ordering = ("order", "id")

    def __str__(self):
        return self.text[:70]


class QuizAttempt(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
        verbose_name="Студент",
    )

    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="attempts", verbose_name="Тест"
    )

    answers = models.JSONField(
        default=dict, blank=True, verbose_name="Відповіді студента"
    )

    score = models.PositiveIntegerField(default=0, verbose_name="Набрані бали")

    max_score = models.PositiveIntegerField(
        default=0, verbose_name="Максимальна кількість балів"
    )

    passed = models.BooleanField(default=False, verbose_name="Тест складено")

    started_at = models.DateTimeField(
        auto_now_add=True, verbose_name="Початок проходження"
    )

    completed_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Завершення проходження"
    )

    class Meta:
        verbose_name = "Спроба проходження тесту"
        verbose_name_plural = "Спроби проходження тестів"
        ordering = ("-started_at",)

    def __str__(self):
        return f"{self.student} — {self.quiz.title}"

    @property
    def percentage(self):
        if self.max_score == 0:
            return 0

        return round(self.score / self.max_score * 100, 2)
