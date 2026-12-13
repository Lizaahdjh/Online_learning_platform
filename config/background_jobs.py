import logging
import queue
import threading
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Callable

logger = logging.getLogger(__name__)


class BackgroundJobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QueueFullError(Exception):
    """Черга переповнена."""


@dataclass
class Job:
    job_id: uuid.UUID
    work: Callable[[], None]
    status: BackgroundJobStatus = BackgroundJobStatus.PENDING
    error: str | None = None


class BackgroundTaskQueue:
    """Черга фонових задач (аналог Channel<T> у C#)."""

    def __init__(self, capacity: int = 100):
        self._queue: queue.Queue = queue.Queue(maxsize=capacity)
        self._statuses: dict[uuid.UUID, dict] = {}
        self._lock = threading.Lock()

    def create_job(self, work: Callable[[], None]) -> uuid.UUID:
        """Створює задачу, кладе в чергу неблокуюче і повертає job_id."""
        job_id = uuid.uuid4()
        job = Job(job_id=job_id, work=work)

        with self._lock:
            self._statuses[job_id] = {
                "status": BackgroundJobStatus.PENDING,
                "error": None,
            }

        try:
            self._queue.put_nowait(job)
        except queue.Full as exc:
            with self._lock:
                self._statuses.pop(job_id, None)

            logger.warning("Background queue is full. Job %s rejected.", job_id)
            raise QueueFullError(
                "Черга фонових задач переповнена. Спробуйте пізніше."
            ) from exc

        return job_id

    def dequeue(self, timeout: float = 1.0) -> Job | None:
        """Бере задачу з черги. Повертає None для сигналу зупинки."""
        item = self._queue.get(timeout=timeout)

        if item is None:
            return None

        return item

    def set_status(
        self,
        job_id: uuid.UUID,
        status: BackgroundJobStatus,
        error: str | None = None,
    ):
        with self._lock:
            if job_id not in self._statuses:
                self._statuses[job_id] = {"status": status, "error": None}
            else:
                self._statuses[job_id]["status"] = status
            if error is not None:
                self._statuses[job_id]["error"] = error

    def get_status(self, job_id: uuid.UUID) -> BackgroundJobStatus | None:
        with self._lock:
            entry = self._statuses.get(job_id)
            return entry["status"] if entry else None

    def get_full_status(self, job_id: uuid.UUID) -> dict | None:
        with self._lock:
            entry = self._statuses.get(job_id)
            if entry is None:
                return None
            return {
                "status": entry["status"],
                "error": entry["error"],
            }


# Singleton
task_queue = BackgroundTaskQueue()
