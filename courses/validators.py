from django.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_course_cover(file):
    """Валідація обкладинки курсу: JPEG/PNG до 5 MB."""
    # 1. Перевірка порожнього файлу
    if file.size == 0:
        raise ValidationError("Файл порожній. Завантажте справжнє зображення.")

    # 2. Перевірка розміру
    if file.size > MAX_FILE_SIZE:
        raise ValidationError(
            f"Файл занадто великий. Максимум {MAX_FILE_SIZE // (1024 * 1024)} MB."
        )

    # 3. Перевірка розширення
    import os

    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Непідтримуване розширення '{ext}'. "
            f"Дозволено: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    # 4. MIME-тип
    content_type = getattr(file, "content_type", "")
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise ValidationError(f"Непідтримуваний тип файлу '{content_type}'.")

    return file
