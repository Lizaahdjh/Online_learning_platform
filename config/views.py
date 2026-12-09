from uuid import UUID

from django.db import connection
from django.db.utils import OperationalError
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.background_jobs import task_queue


@require_GET
def health_check(request):
    """Службовий endpoint: застосунок живий і БД відповідає."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except OperationalError:
        return JsonResponse(
            {"status": "error", "database": "unavailable"},
            status=503,
        )

    return JsonResponse({"status": "ok", "database": "ok"}, status=200)


@api_view(["GET"])
def job_status(request, job_id):
    """GET /jobs/{job_id}/ — стан фонової задачі."""
    try:
        job_uuid = UUID(job_id)
    except ValueError:
        return Response(
            {"detail": "Invalid UUID."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    status_value = task_queue.get_status(job_uuid)
    if status_value is None:
        return Response(
            {
                "type": "about:blank",
                "title": "Ресурс не знайдено",
                "status": 404,
                "detail": f"Job {job_id} not found.",
            },
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response({"job_id": job_id, "status": status_value.value})
