from uuid import UUID

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.background_jobs import task_queue
from config.health import HealthService


@require_GET
def health_check(request):
    """Службовий endpoint: застосунок живий і БД відповідає."""
    body, http_status = HealthService.status()
    return JsonResponse(body, status=http_status)


def _not_found_problem(job_id: str) -> dict:
    """Формує RFC 7807-проблему для відсутнього job."""
    return {
        "type": "about:blank",
        "title": "Ресурс не знайдено",
        "status": 404,
        "detail": f"Job {job_id} not found.",
    }


@extend_schema(
    summary="Отримання статусу фонового завдання",
    description="Повертає поточний статус завдання за його UUID.",
    responses={
        200: {
            "type": "object",
            "properties": {
                "job_id": {"type": "string", "format": "uuid"},
                "status": {"type": "string"},
            },
            "required": ["job_id", "status"],
        },
        400: {
            "type": "object",
            "properties": {
                "detail": {"type": "string", "example": "Invalid UUID."},
            },
            "required": ["detail"],
        },
        404: {
            "type": "object",
            "properties": {
                "type": {"type": "string", "example": "about:blank"},
                "title": {"type": "string", "example": "Ресурс не знайдено"},
                "status": {"type": "integer", "example": 404},
                "detail": {"type": "string", "example": "Job ... not found."},
            },
            "required": ["type", "title", "status", "detail"],
        },
    },
)
@api_view(["GET"])
def job_status(request, job_id):
    """GET /jobs/{job_id}/ — отримання стану фонового завдання."""
    try:
        job_uuid = UUID(job_id)
    except ValueError:
        return Response(
            {"detail": "Invalid UUID."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    entry = task_queue.get_full_status(job_uuid)

    if entry is None:
        return Response(
            _not_found_problem(job_id),
            status=status.HTTP_404_NOT_FOUND,
        )

    result = {
        "job_id": job_id,
        "status": entry["status"].value,
    }
    if entry.get("error"):
        result["error"] = entry["error"]
    return Response(result)
