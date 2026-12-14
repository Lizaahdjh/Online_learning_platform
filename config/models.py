import uuid

from django.db import models


class BackgroundJobStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class BackgroundJobType(models.TextChoices):
    GENERATE_LESSON_DESCRIPTION = (
        "generate_lesson_description",
        "Generate lesson description",
    )
    SEND_ENROLLMENT_CONFIRMATION = (
        "send_enrollment_confirmation",
        "Send enrollment confirmation",
    )


class BackgroundJob(models.Model):
    """Фонове завдання, що зберігається в БД для спільного доступу API та worker."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_type = models.CharField(
        max_length=100,
        choices=BackgroundJobType.choices,
    )
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20,
        choices=BackgroundJobStatus.choices,
        default=BackgroundJobStatus.PENDING,
        db_index=True,
    )
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=["status", "created_at"],
                name="bg_job_status_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.job_type} ({self.id}) [{self.status}]"
