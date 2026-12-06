from config.exceptions import (
    ConflictException,
    NotFoundException,
    UnprocessableException,
)


class QuizNotFoundError(NotFoundException):
    """Тест не знайдено."""


class QuizNotPublishedError(UnprocessableException):
    """Тест ще не опубліковано."""


class AttemptsExhaustedError(ConflictException):
    """Вичерпано максимальну кількість спроб."""
