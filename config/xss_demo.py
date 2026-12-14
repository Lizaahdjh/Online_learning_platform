"""Демо stored XSS + output encoding (Практична №18).

Запускається лише при DEBUG=True. Не додавати до prod-маршрутів.
"""

from django.http import Http404, HttpResponse
from django.utils.html import escape

from courses.models import Course


def _render_card(course: Course, encode: bool) -> str:
    title = course.title
    description = course.description or ""
    if encode:
        title = escape(title)
        description = escape(description)

    return f"""<!doctype html>
<html lang="uk">
<meta charset="utf-8">
<title>Course — HTML-картка</title>
<body style="font: 20px/1.6 system-ui, sans-serif; max-width: 800px;
             margin: 3rem auto; padding: 0 1rem">
<p>Картку сформовано на backend. Кодування: {"увімкнено" if encode else "вимкнено"}.</p>
<h1>{title}</h1>
<div id="description" style="white-space: pre-wrap; overflow-wrap: anywhere">
{description}</div>
</body>
</html>"""


def unsafe_card(request, course_id: int):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist as exc:
        raise Http404("Course not found") from exc
    return HttpResponse(
        _render_card(course, encode=False),
        content_type="text/html; charset=utf-8",
    )


def safe_card(request, course_id: int):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist as exc:
        raise Http404("Course not found") from exc
    resp = HttpResponse(
        _render_card(course, encode=True),
        content_type="text/html; charset=utf-8",
    )
    resp["Content-Security-Policy"] = "default-src 'self'"
    return resp
