import time
from uuid import uuid4

import pytest

from config.background_jobs import BackgroundJobStatus, task_queue
from config.background_worker import BackgroundTaskWorker


@pytest.fixture(scope="module", autouse=True)
def start_background_worker():
    worker = BackgroundTaskWorker()
    worker.start()

    yield

    worker.stop()
    worker.join(timeout=3)


def wait_for_status(job_id, expected_status, timeout=5):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        current_status = task_queue.get_status(job_id)

        if current_status == expected_status:
            return current_status

        time.sleep(0.05)

    return task_queue.get_status(job_id)


@pytest.mark.django_db
class TestBackgroundJobs:

    def test_create_and_get_job_status(self):
        """Перевірка переходу задачі зі стану виконання в DONE."""
        job_id = task_queue.create_job(work=lambda: None)

        assert (
            wait_for_status(
                job_id,
                BackgroundJobStatus.DONE,
            )
            == BackgroundJobStatus.DONE
        )

    def test_failed_job(self):
        """Перевірка переходу задачі в FAILED після помилки."""

        def failing_work():
            raise ValueError("Test error")

        job_id = task_queue.create_job(work=failing_work)

        assert (
            wait_for_status(
                job_id,
                BackgroundJobStatus.FAILED,
            )
            == BackgroundJobStatus.FAILED
        )

    def test_unknown_job_returns_none(self):
        """Перевірка відсутності задачі з невідомим UUID."""
        assert task_queue.get_status(uuid4()) is None
