import logging
import queue
import threading

from config.background_jobs import BackgroundJobStatus, task_queue

logger = logging.getLogger(__name__)


class BackgroundTaskWorker(threading.Thread):
    """Фоновий обробник задач з коректною зупинкою."""

    def __init__(self):
        super().__init__(daemon=True, name="BackgroundTaskWorker")
        self._stop_event = threading.Event()

    def run(self):
        logger.info("BackgroundTaskWorker started.")
        while not self._stop_event.is_set():
            try:
                job = task_queue.dequeue(timeout=1.0)
            except queue.Empty:
                continue
            except Exception:
                logger.exception("BackgroundTaskWorker dequeue error.")
                continue

            if job is None:
                continue

            task_queue.set_status(job.job_id, BackgroundJobStatus.PROCESSING)
            try:
                job.work()
                task_queue.set_status(job.job_id, BackgroundJobStatus.DONE)
                logger.info("Job %s completed.", job.job_id)
            except Exception as exc:
                task_queue.set_status(
                    job.job_id,
                    BackgroundJobStatus.FAILED,
                    error=str(exc),
                )
                logger.exception("Job %s failed: %s", job.job_id, exc)

        logger.info("BackgroundTaskWorker stopped.")

    def stop(self):
        """Коректна зупинка: встановлює прапорець і «будить» worker через put(None)."""
        self._stop_event.set()
        try:
            # «Будимо» потік, щоб він вийшов з queue.get()
            task_queue._queue.put_nowait(None)
        except queue.Full:
            pass


# Singleton
background_worker = BackgroundTaskWorker()
