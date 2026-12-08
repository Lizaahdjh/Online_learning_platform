import os

from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf", ".mp4", ".webm"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "video/mp4",
    "video/webm",
}


def validate_lesson_material(file):
    """Валідація типу та розміру файлу матеріалу уроку."""
    # 1. Перевірка порожнього файлу
    if file.size == 0:
        raise ValidationError("Файл порожній. Завантажте справжній документ.")

    # 2. Перевірка розміру (з налаштувань)
    max_size_mb = settings.FILE_UPLOAD_MAX_SIZE_MB
    max_size_bytes = max_size_mb * 1024 * 1024
    if file.size > max_size_bytes:
        raise ValidationError(f"Файл занадто великий. Максимум {max_size_mb} MB.")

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
