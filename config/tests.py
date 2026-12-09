import time
from uuid import uuid4

import pytest

from config.background_jobs import BackgroundJobStatus, task_queue


@pytest.mark.django_db
class TestBackgroundJobs:
    def test_create_and_get_job_status(self):
        """Створює задачу, перевіряє PENDING → DONE."""
        job_id = task_queue.create_job(work=lambda: None)
        assert task_queue.get_status(job_id) == BackgroundJobStatus.PENDING

        # Даємо час на виконання (обробник працює в фоні)
        time.sleep(1)
        assert task_queue.get_status(job_id) == BackgroundJobStatus.DONE

    def test_failed_job(self):
        """Задача з помилкою → FAILED."""

        def failing_work():
            raise ValueError("Test error")

        job_id = task_queue.create_job(work=failing_work)
        time.sleep(1)
        assert task_queue.get_status(job_id) == BackgroundJobStatus.FAILED

    def test_unknown_job_returns_none(self):
        assert task_queue.get_status(uuid4()) is None
