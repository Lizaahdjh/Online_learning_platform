import logging

from .exceptions import LessonNotFoundError
from .repositories import LessonRepository

logger = logging.getLogger(__name__)


class LessonService:
    @staticmethod
    def get_queryset(detail=False):
        if detail:
            return LessonRepository.detail_queryset()
        return LessonRepository.list_queryset()

    @staticmethod
    def get_lesson(lesson_id):
        lesson = LessonRepository.get_by_id(lesson_id)
        if not lesson:
            raise LessonNotFoundError(f"Урок з id={lesson_id} не знайдено.")
        return lesson

    @staticmethod
    def create_lesson(data):
        logger.info("Creating lesson: %s", data.get("title"))
        return LessonRepository.create(data)

    @staticmethod
    def update_lesson(lesson, data):
        return LessonRepository.update(lesson, data)

    @staticmethod
    def delete_lesson(lesson):
        LessonRepository.delete(lesson)
