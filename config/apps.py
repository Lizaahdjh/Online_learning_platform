import os

from django.apps import AppConfig


class ConfigAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "config"

    def ready(self):
        # Запускаємо фоновий обробник лише в runserver (не в тестах)
        if os.environ.get("RUN_MAIN") == "true" or not os.environ.get(
            "PYTEST_CURRENT_TEST"
        ):
            from config.background_worker import background_worker

            if not background_worker.is_alive():
                background_worker.start()
