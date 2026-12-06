from django.contrib import admin

from .models import Lesson, LessonMaterial


class LessonMaterialInline(admin.TabularInline):
    model = LessonMaterial
    extra = 1


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "course",
        "lesson_type",
        "order",
        "is_published",
        "duration_minutes",
    )
    list_filter = ("lesson_type", "is_published", "course")
    search_fields = ("title", "content")
    inlines = [LessonMaterialInline]


@admin.register(LessonMaterial)
class LessonMaterialAdmin(admin.ModelAdmin):
    list_display = ("title", "lesson", "uploaded_at")
    search_fields = ("title",)
