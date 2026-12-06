from django.contrib import admin

from .models import Question, Quiz, QuizAttempt


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "lesson",
        "passing_score",
        "time_limit_minutes",
        "is_published",
    )
    list_filter = ("is_published",)
    search_fields = ("title",)
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("__str__", "quiz", "points", "order")
    list_filter = ("quiz",)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "quiz",
        "score",
        "max_score",
        "passed",
        "started_at",
    )
    list_filter = ("passed",)
    search_fields = ("student__username", "quiz__title")
    raw_id_fields = ("student", "quiz")
