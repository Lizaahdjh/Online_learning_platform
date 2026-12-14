import logging
import uuid

from django.db import transaction

from config.models import BackgroundJob, BackgroundJobStatus, BackgroundJobType

logger = logging.getLogger(__name__)


class QueueFullError(Exception):
    """Черга переповнена."""


class BackgroundTaskQueue:
    """Черга фонових задач у БД (спільна для API та окремих worker-процесів)."""

    def __init__(self, capacity: int = 100):
        self.capacity = capacity

    def create_job(
        self,
        job_type: str | BackgroundJobType,
        payload: dict | None = None,
    ) -> uuid.UUID:
        """Створює задачу в БД і повертає job_id."""
        active_count = BackgroundJob.objects.filter(
            status__in=[
                BackgroundJobStatus.PENDING.value,
                BackgroundJobStatus.PROCESSING.value,
            ]
        ).count()

        if active_count >= self.capacity:
            logger.warning(
                "Background queue is full (%s/%s).", active_count, self.capacity
            )
            raise QueueFullError(
                "Черга фонових задач переповнена. Спробуйте пізніше."
            )

        job = BackgroundJob.objects.create(
            job_type=str(job_type),
            payload=payload or {},
            status=BackgroundJobStatus.PENDING.value,
        )
        return job.id

    def claim_next_job(self) -> BackgroundJob | None:
        """
        Атомарно захоплює наступну задачу зі статусом PENDING
        з використанням SELECT ... FOR UPDATE SKIP LOCKED.
        """
        with transaction.atomic():
            job = (
                BackgroundJob.objects.select_for_update(skip_locked=True)
                .filter(status=BackgroundJobStatus.PENDING.value)
                .order_by("created_at")
                .first()
            )
            if job is None:
                return None

            job.status = BackgroundJobStatus.PROCESSING.value
            job.save(update_fields=["status", "updated_at"])
            return job

    def set_status(
        self,
        job_id: uuid.UUID,
        status: BackgroundJobStatus,
        error: str | None = None,
    ):
        fields: dict = {"status": str(status)}
        if error is not None:
            fields["error"] = error
        BackgroundJob.objects.filter(pk=job_id).update(**fields)

    def get_status(self, job_id: uuid.UUID) -> BackgroundJobStatus | None:
        status_val = (
            BackgroundJob.objects.filter(pk=job_id)
            .values_list("status", flat=True)
            .first()
        )
        if status_val is None:
            return None
        return BackgroundJobStatus(status_val)

    def get_full_status(self, job_id: uuid.UUID) -> dict | None:
        entry = (
            BackgroundJob.objects.filter(pk=job_id)
            .values("status", "error")
            .first()
        )
        if entry is None:
            return None
        return {
            "status": BackgroundJobStatus(entry["status"]),
            "error": entry["error"] or None,
        }


# Singleton
task_queue = BackgroundTaskQueue()
