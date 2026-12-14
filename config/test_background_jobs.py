from unittest.mock import patch
from uuid import uuid4

import pytest

from config.background_jobs import (
    BackgroundJobStatus,
    BackgroundJobType,
    task_queue,
)
from config.background_worker import execute_job
from config.models import BackgroundJob


@pytest.mark.django_db
class TestBackgroundJobs:
    def test_create_and_get_job_status(self):
        """Перевірка створення задачі в БД, захоплення worker-ом та переходу в DONE."""
        job_id = task_queue.create_job(
            job_type=BackgroundJobType.SEND_ENROLLMENT_CONFIRMATION,
            payload={"email": "student@example.com"},
        )
        assert task_queue.get_status(job_id) == BackgroundJobStatus.PENDING

        claimed = task_queue.claim_next_job()
        assert claimed is not None
        assert claimed.id == job_id
        assert task_queue.get_status(job_id) == BackgroundJobStatus.PROCESSING

        with patch("config.background_worker.send_confirmation") as mock_send:
            execute_job(claimed)
            mock_send.assert_called_once_with("student@example.com")

        task_queue.set_status(job_id, BackgroundJobStatus.DONE)
        assert task_queue.get_status(job_id) == BackgroundJobStatus.DONE

    def test_claim_next_job_does_not_return_already_claimed(self):
        """Захист від повторного захоплення задачі."""
        job_id = task_queue.create_job(
            job_type=BackgroundJobType.SEND_ENROLLMENT_CONFIRMATION,
            payload={"email": "student@example.com"},
        )
        first = task_queue.claim_next_job()
        second = task_queue.claim_next_job()

        assert first is not None and first.id == job_id
        assert second is None

    def test_failed_job_sets_error(self):
        """Перевірка переходу задачі в FAILED зі збереженням тексту помилки."""
        job_id = task_queue.create_job(
            job_type="unknown_type",
            payload={},
        )
        claimed = BackgroundJob.objects.get(pk=job_id)
        with pytest.raises(ValueError, match="Невідомий тип завдання"):
            execute_job(claimed)

        task_queue.set_status(job_id, BackgroundJobStatus.FAILED, error="Boom")
        full = task_queue.get_full_status(job_id)
        assert full == {"status": BackgroundJobStatus.FAILED, "error": "Boom"}

    def test_unknown_job_returns_none(self):
        """Перевірка відсутності задачі з невідомим UUID."""
        assert task_queue.get_status(uuid4()) is None
