"""Валідатори для захисту вхідних даних (Практична №23).

NoControlCharactersValidator — забороняє керувальні символи
(\u0000, \n, \r, тощо) в однорядкових полях.
"""

import unicodedata

from django.core.exceptions import ValidationError


def no_control_characters(value: str, allow_line_breaks: bool = False):
    """Забороняє керувальні символи в рядку.

    - allow_line_breaks=True — дозволяє \n і \r (для багаторядкового опису).
    - Інші керувальні символи (unicodedata.category(c) == "Cc") — заборонені.
    - Звичайні літери, апострофи, дефіси — пропускаються.
    """
    if not isinstance(value, str):
        return
    for char in value:
        if char in ("\n", "\r") and allow_line_breaks:
            continue
        if unicodedata.category(char) == "Cc":
            raise ValidationError(
                "Поле містить неприпустимі керувальні символи.",
                code="control_characters",
            )
    return value
