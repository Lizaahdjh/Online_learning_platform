import random
from datetime import datetime, timedelta, timezone

from django.core.management.base import BaseCommand
from django.db import transaction

from courses.models import Category, Course
from users.models import User


class Command(BaseCommand):
    help = "Створює 100 000 курсів для вимірювання продуктивності."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=100_000)
        parser.add_argument("--batch-size", type=int, default=2000)
        parser.add_argument("--reset", action="store_true")

    def handle(self, *args, **options):
        count = options["count"]
        batch_size = options["batch_size"]
        reset = options["reset"]

        prefix = "Performance course "
        existing = Category.objects.filter(name__startswith=prefix)
        if existing.exists():
            if not reset:
                self.stdout.write(
                    self.style.WARNING(
                        "Тестові дані вже існують. Використайте --reset для заміни."
                    )
                )
                return
            self.stdout.write("Видаляємо попередні тестові дані...")
            Course.objects.filter(category__name__startswith=prefix).delete()
            existing.delete()

        categories = [
            Category.objects.create(name=f"{prefix}{i:02d}") for i in range(10)
        ]

        teacher = User.objects.filter(role="teacher").first()
        if not teacher:
            teacher = User.objects.create_user(
                username="perf_teacher", password="pass", role="teacher"
            )

        first_date = datetime(2030, 1, 1, tzinfo=timezone.utc)
        total_created = 0

        for offset in range(0, count, batch_size):
            current_batch = min(batch_size, count - offset)
            courses = []
            for i in range(offset, offset + current_batch):
                courses.append(
                    Course(
                        title=f"Performance course {i + 1:06d}",
                        description="Generated data for performance testing.",
                        category=random.choice(categories),
                        teacher=teacher,
                        level="beginner",
                        price=(i % 1000) * 10,
                        duration_hours=i % 100,
                        status="published" if i % 2 == 0 else "draft",
                        created_at=first_date + timedelta(minutes=i),
                    )
                )
            with transaction.atomic():
                Course.objects.bulk_create(courses)
            total_created += current_batch
            self.stdout.write(f"Створено {total_created}/{count}")

        self.stdout.write(self.style.SUCCESS(f"Успішно створено {count} курсів."))
