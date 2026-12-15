"""Простий HTTP-сервер для демо CORS (аналог serve.cjs у PDF).

Віддає один HTML-файл на двох портах (3000, 3001), щоб порівняти
дозволений і недозволений origin без зміни коду сторінки.

Запуск (з кореня проєкту):
    python cors_demo/serve.py

Потім відкрийте:
    http://127.0.0.1:3000   — дозволений origin
    http://127.0.0.1:3001   — недозволений origin

API має працювати на http://127.0.0.1:8000 (python manage.py runserver).
"""

import http.server
import os
import socketserver
import threading

HTML_PATH = os.path.join(
    os.path.dirname(__file__), "templates", "cors_demo", "page.html"
)
PORTS = [3000, 3001]


def _make_handler(html_bytes: bytes):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_bytes)

        def log_message(self, format, *args):
            # Тихо — не засмічувати консоль
            pass

    return Handler


def main():
    with open(HTML_PATH, "rb") as f:
        html_bytes = f.read()

    servers = []
    for port in PORTS:
        handler = _make_handler(html_bytes)
        httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        servers.append(httpd)
        print(f"Сторінка: http://127.0.0.1:{port}")

    print("Натисніть Ctrl+C для зупинки.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nЗупинка...")
        for httpd in servers:
            httpd.shutdown()
        print("Зупинено.")


if __name__ == "__main__":
    main()
