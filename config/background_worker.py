import logging
import threading

from config.background_jobs import BackgroundJobStatus, task_queue

logger = logging.getLogger(__name__)


class BackgroundTaskWorker(threading.Thread):
    """
    Фоновий обробник (аналог BackgroundService у C#).
    Читає чергу в циклі, виконує задачі, ловить помилки.
    """

    def __init__(self):
        super().__init__(daemon=True, name="BackgroundTaskWorker")
        self._stop_event = threading.Event()

    def run(self):
        logger.info("BackgroundTaskWorker started.")
        while not self._stop_event.is_set():
            try:
                job = task_queue.dequeue()
                task_queue.set_status(job.job_id, BackgroundJobStatus.PROCESSING)
                try:
                    job.work()
                    task_queue.set_status(job.job_id, BackgroundJobStatus.DONE)
                    logger.info("Job %s completed.", job.job_id)
                except Exception as exc:
                    task_queue.set_status(
                        job.job_id, BackgroundJobStatus.FAILED, error=str(exc)
                    )
                    logger.exception("Job %s failed: %s", job.job_id, exc)
            except Exception:
                logger.exception("BackgroundTaskWorker loop error.")

    def stop(self):
        self._stop_event.set()


# Singleton
background_worker = BackgroundTaskWorker()
