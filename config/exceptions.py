import logging
import uuid

from django.core.exceptions import RequestDataTooBig
from django.db import IntegrityError
from django.db.models import ProtectedError, RestrictedError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class DomainException(APIException):
    """Базовий виняток предметної області (аналог EventHub.Domain.Exceptions)."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Помилка предметної області."
    default_code = "domain_error"


class NotFoundException(DomainException):
    """Ресурс не знайдено (404)."""

    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Ресурс не знайдено."
    default_code = "not_found"


class ConflictException(DomainException):
    """Конфлікт із поточним станом (409)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Конфлікт із поточним станом ресурсу."
    default_code = "conflict"


class UnprocessableException(DomainException):
    """Бізнес-правило не дозволяє операцію (422)."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Бізнес-правило не дозволяє операцію."
    default_code = "unprocessable"


class DomainValidationException(DomainException):
    """Помилка валідації бізнес-правила (400)."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Помилка валідації."
    default_code = "validation_error"


def _get_trace_id(request):
    """Генерує або повертає traceId для поточного запиту."""
    if not hasattr(request, "_trace_id"):
        request._trace_id = request.headers.get("X-Request-Id", str(uuid.uuid4()))
    return request._trace_id


def rfc7807_exception_handler(exc, context):
    """
    Глобальний обробник винятків у форматі RFC 7807 (Problem Details).

    Аналог ExceptionHandlingMiddleware у ASP.NET Core.
    Мапінг:
      - DomainException → свій status_code
      - ValidationError → 400
      - NotFoundException / Http404 → 404
      - ConflictException → 409
      - UnprocessableException → 422
      - NotAuthenticated → 401
      - PermissionDenied → 403
      - ProtectedError / RestrictedError / IntegrityError → 409
      - RequestDataTooBig → 413
      - невідомі → 500 (без stack trace клієнту, але з traceback у логах)
    """
    request = context.get("request")
    trace_id = _get_trace_id(request) if request else str(uuid.uuid4())

    # Завелике тіло запиту — 413 (аналог Kestrel MaxRequestBodySize).
    if isinstance(exc, RequestDataTooBig):
        return Response(
            {
                "type": "about:blank",
                "title": "Request body too large",
                "status": status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                "detail": "The request body exceeds the allowed size.",
                "instance": request.path if request else None,
                "traceId": trace_id,
            },
            status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    # Порушення цілісності БД — це конфлікт зі станом даних (409), а не 500.
    # Деталі СУБД клієнту не розкриваються.
    if isinstance(exc, ProtectedError | RestrictedError):
        exc = ConflictException(
            "Операцію неможливо виконати: існують пов'язані об'єкти."
        )
    elif isinstance(exc, IntegrityError):
        exc = ConflictException("Порушення обмежень цілісності даних.")

    # Стандартна обробка DRF
    response = exception_handler(exc, context)

    # Невідомий виняток — 500 (без деталей клієнту, але з traceback у логах)
    if response is None:
        logger.error("Unhandled exception (traceId=%s)", trace_id, exc_info=exc)
        return Response(
            {
                "type": "about:blank",
                "title": "Внутрішня помилка сервера",
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "detail": "Сталася непередбачена помилка.",
                "instance": request.path if request else None,
                "traceId": trace_id,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    data = response.data
    status_code = response.status_code
    problem = {
        "type": "about:blank",
        "title": _title_for_status(status_code),
        "status": status_code,
        "instance": request.path if request else None,
        "traceId": trace_id,
    }

    if isinstance(data, dict):
        if "detail" in data and len(data) == 1:
            problem["detail"] = str(data["detail"])
        else:
            problem["detail"] = "Помилка валідації вхідних даних."
            invalid_params = []
            for field, errors in data.items():
                if isinstance(errors, (list, tuple)):
                    reasons = [str(e) for e in errors]
                elif isinstance(errors, dict):
                    reasons = [f"{k}: {v}" for k, v in errors.items()]
                else:
                    reasons = [str(errors)]
                invalid_params.append({"name": field, "reason": reasons})
            problem["invalid_params"] = invalid_params
    elif isinstance(data, list):
        problem["detail"] = "; ".join(str(e) for e in data)
    else:
        problem["detail"] = str(data)

    # Мутуємо оригінальну відповідь, щоб зберегти заголовки
    # (WWW-Authenticate для 401, Allow для 405, Retry-After для 429).
    response.data = problem
    return response


def _title_for_status(status_code):
    mapping = {
        400: "Помилка валідації",
        401: "Не автентифіковано",
        403: "Доступ заборонено",
        404: "Ресурс не знайдено",
        409: "Конфлікт",
        413: "Тіло запиту завелике",
        422: "Бізнес-правило не дозволяє операцію",
        500: "Внутрішня помилка сервера",
    }
    return mapping.get(status_code, "Помилка запиту")
