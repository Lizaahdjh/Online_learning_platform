import logging
import threading

from django.db import close_old_connections

from config.background_jobs import (
    BackgroundJobStatus,
    BackgroundJobType,
    task_queue,
)
from config.llm_service import call_llm
from config.models import BackgroundJob
from enrollments.confirmation import send_confirmation

logger = logging.getLogger(__name__)


def execute_job(job: BackgroundJob) -> None:
    """Виконує фонове завдання відповідно до його типу."""
    if job.job_type == BackgroundJobType.GENERATE_LESSON_DESCRIPTION:
        _handle_generate_lesson_description(job.payload)
    elif job.job_type == BackgroundJobType.SEND_ENROLLMENT_CONFIRMATION:
        _handle_send_enrollment_confirmation(job.payload)
    else:
        raise ValueError(f"Невідомий тип завдання: {job.job_type}")


def _handle_generate_lesson_description(payload: dict) -> None:
    from lessons.models import Lesson

    lesson_id = payload["lesson_id"]
    title = payload["title"]
    topic = payload.get("topic") or "загальна тема"

    prompt = (
        f"Напиши короткий опис (2-3 речення) для уроку '{title}' "
        f"на тему '{topic}'. Мова: українська."
    )
    result = call_llm(prompt, max_tokens=300)

    if not result.success or not result.text or not result.text.strip():
        error = result.error or "LLM returned an empty description."
        logger.error("LLM failed for lesson %s: %s", lesson_id, error)
        raise RuntimeError(error)

    try:
        obj = Lesson.objects.get(pk=lesson_id)
        obj.description = result.text.strip()
        obj.save(update_fields=["description"])
        logger.info("Lesson %s description updated via LLM.", lesson_id)
    except Lesson.DoesNotExist:
        logger.warning("Lesson %s no longer exists.", lesson_id)


def _handle_send_enrollment_confirmation(payload: dict) -> None:
    email = payload["email"]
    send_confirmation(email)


class BackgroundTaskWorker(threading.Thread):
    def __init__(self, poll_interval: float = 0.5):
        super().__init__(daemon=True, name="BackgroundTaskWorker")
        self._stop_event = threading.Event()
        self.poll_interval = poll_interval

    def run(self):
        logger.info("BackgroundTaskWorker started.")

        while not self._stop_event.is_set():
            try:
                close_old_connections()
                job = task_queue.claim_next_job()
            except Exception:
                logger.exception("BackgroundTaskWorker claim_next_job error.")
                self._stop_event.wait(timeout=self.poll_interval)
                continue

            if job is None:
                self._stop_event.wait(timeout=self.poll_interval)
                continue

            try:
                execute_job(job)
                task_queue.set_status(job.id, BackgroundJobStatus.DONE)
                logger.info("Job %s (%s) completed.", job.id, job.job_type)
            except Exception as exc:
                task_queue.set_status(
                    job.id,
                    BackgroundJobStatus.FAILED,
                    error=str(exc),
                )
                logger.exception("Job %s (%s) failed: %s", job.id, job.job_type, exc)
            finally:
                close_old_connections()

        logger.info("BackgroundTaskWorker stopped.")

    def stop(self):
        self._stop_event.set()


background_worker = BackgroundTaskWorker()
