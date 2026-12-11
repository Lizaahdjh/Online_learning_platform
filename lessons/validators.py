import os

from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_FILE_TYPES = {
    ".pdf": {
        "mime_type": "application/pdf",
        "signature": lambda content: content.startswith(b"%PDF-"),
    },
    ".mp4": {
        "mime_type": "video/mp4",
        "signature": lambda content: (len(content) >= 8 and content[4:8] == b"ftyp"),
    },
    ".webm": {
        "mime_type": "video/webm",
        "signature": lambda content: content.startswith(b"\x1a\x45\xdf\xa3"),
    },
}


def validate_lesson_material(file):
    if file.size == 0:
        raise ValidationError("Файл порожній. Завантажте непорожній файл.")

    max_size_mb = settings.FILE_UPLOAD_MAX_SIZE_MB
    max_size_bytes = max_size_mb * 1024 * 1024

    if file.size > max_size_bytes:
        raise ValidationError(
            f"Файл завеликий. Максимальний розмір — {max_size_mb} MB."
        )

    extension = os.path.splitext(file.name)[1].lower()

    if extension not in ALLOWED_FILE_TYPES:
        allowed = ", ".join(sorted(ALLOWED_FILE_TYPES))
        raise ValidationError(
            f"Непідтримуване розширення '{extension}'. Дозволено: {allowed}."
        )

    file_type = ALLOWED_FILE_TYPES[extension]
    content_type = getattr(file, "content_type", "")

    if content_type and content_type != file_type["mime_type"]:
        raise ValidationError(
            f"Невідповідний MIME-тип. Для {extension} очікується "
            f"{file_type['mime_type']}."
        )

    try:
        file.seek(0)
        signature = file.read(16)
        file.seek(0)
    except (AttributeError, OSError) as error:
        raise ValidationError("Не вдалося перевірити вміст файлу.") from error

    if not file_type["signature"](signature):
        raise ValidationError("Вміст файлу не відповідає заявленому формату.")

    return file
