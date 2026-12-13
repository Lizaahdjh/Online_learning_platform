import os

from django.apps import AppConfig


class ConfigAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "config"

    def ready(self):
        # Запускаємо worker ТІЛЬКИ при `python manage.py runserver`
        # і ТІЛЬКИ в дочірньому процесі (RUN_MAIN == "true")
        if os.environ.get("RUN_MAIN") != "true":
            return

        from config.background_worker import background_worker

        if not background_worker.is_alive():
            background_worker.start()
