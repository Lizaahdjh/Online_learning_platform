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


@dataclass
class Job:
    job_id: uuid.UUID
    work: Callable[[], None]
    status: BackgroundJobStatus = BackgroundJobStatus.PENDING
    error: str | None = None


class BackgroundTaskQueue:
    """
    Черга фонових задач (аналог Channel<T> у C#).
    Використовує queue.Queue (потокобезпечна).
    """

    def __init__(self, capacity: int = 100):
        self._queue = queue.Queue(maxsize=capacity)
        self._statuses: dict[uuid.UUID, BackgroundJobStatus] = {}
        self._lock = threading.Lock()

    def create_job(self, work: Callable[[], None]) -> uuid.UUID:
        """Створює задачу, зберігає її в черзі та повертає job_id."""
        job_id = uuid.uuid4()
        with self._lock:
            self._statuses[job_id] = BackgroundJobStatus.PENDING
        job = Job(job_id=job_id, work=work)
        self._queue.put(job)
        return job_id

    def dequeue(self) -> Job:
        """Бере задачу з черги (блокує, якщо порожня)."""
        return self._queue.get()

    def set_status(
        self, job_id: uuid.UUID, status: BackgroundJobStatus, error: str | None = None
    ):
        with self._lock:
            self._statuses[job_id] = status

    def get_status(self, job_id: uuid.UUID) -> BackgroundJobStatus | None:
        with self._lock:
            return self._statuses.get(job_id)


# Singleton
task_queue = BackgroundTaskQueue()
