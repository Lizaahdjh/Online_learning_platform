from rest_framework.exceptions import ValidationError

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 72


def validate_password_strength(value: str):
    """Пароль: 8–72 символи, лише A-Z, a-z, 0-9. Без пробілів.

    Мінімум одна велика, одна мала, одна цифра.
    """
    if not value:
        raise ValidationError("Пароль обов'язковий.")

    if not (PASSWORD_MIN_LENGTH <= len(value) <= PASSWORD_MAX_LENGTH):
        raise ValidationError(
            f"Пароль має містити від {PASSWORD_MIN_LENGTH} "
            f"до {PASSWORD_MAX_LENGTH} символів."
        )

    # Явна перевірка пробілів (на додаток до isalpha/isdigit)
    if any(c.isspace() for c in value):
        raise ValidationError("Пароль не може містити пробіли.")

    if not all(c.isascii() and (c.isalpha() or c.isdigit()) for c in value):
        raise ValidationError(
            "Пароль може містити лише латинські літери A-Z, a-z і цифри 0-9."
        )

    if not any(c.isupper() for c in value):
        raise ValidationError("Пароль має містити щонайменше одну велику літеру.")

    if not any(c.islower() for c in value):
        raise ValidationError("Пароль має містити щонайменше одну малу літеру.")

    if not any(c.isdigit() for c in value):
        raise ValidationError("Пароль має містити щонайменше одну цифру.")

    return value
