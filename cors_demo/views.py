"""Демо CORS: сторінка, що читає API з іншого origin.

Практична №20. Запускається лише при DEBUG=True або pytest.
"""

from django.http import HttpResponse
from django.shortcuts import render


def cors_page(request):
    """GET /cors-demo/ — HTML-сторінка з кнопками (як cors.html у PDF)."""
    return render(request, "cors_demo/page.html")


def cors_page_stub(request):
    """GET /cors-demo/stub/ — мінімальна сторінка для тестів."""
    return HttpResponse(
        "<!doctype html><title>CORS Demo</title>"
        "<h1>CORS Demo</h1>"
        "<button id='events'>Отримати події</button>"
        "<button id='preflight'>Отримати події із X-Demo</button>",
        content_type="text/html; charset=utf-8",
    )
