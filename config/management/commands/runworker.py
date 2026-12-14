import logging

from django.core.management.base import BaseCommand

from config.background_worker import background_worker

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Запускає фоновий обробник завдань"

    def handle(self, *args, **options):
        if background_worker.is_alive():
            self.stdout.write(self.style.WARNING("Background worker вже запущений."))
            return

        self.stdout.write(self.style.SUCCESS("Запуск Background worker..."))

        background_worker.start()

        try:
            while background_worker.is_alive():
                background_worker.join(timeout=0.5)
        except KeyboardInterrupt:
            self.stdout.write("\nЗупинка Background worker...")
        finally:
            if background_worker.is_alive():
                background_worker.stop()
                background_worker.join(timeout=3)

        self.stdout.write(self.style.SUCCESS("Background worker зупинено."))
