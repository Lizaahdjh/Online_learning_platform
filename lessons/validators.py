import os

from django.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf", ".mp4", ".webm"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "video/mp4",
    "video/webm",
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def validate_lesson_material(file):
    """Валідація типу та розміру файлу матеріалу уроку."""
    # 1. Перевірка порожнього файлу
    if file.size == 0:
        raise ValidationError("Файл порожній. Завантажте справжній документ.")

    # 2. Перевірка розміру
    if file.size > MAX_FILE_SIZE:
        raise ValidationError(
            f"Файл занадто великий. Максимум {MAX_FILE_SIZE // (1024 * 1024)} MB."
        )

    # 3. Перевірка розширення
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Непідтримуване розширення '{ext}'. "
            f"Дозволено: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    # 4. MIME-тип (перевірка вмісту)
    content_type = getattr(file, "content_type", "")
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise ValidationError(f"Непідтримуваний тип файлу '{content_type}'.")

    return file
