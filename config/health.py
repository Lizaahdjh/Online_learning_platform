from django.db import connection
from django.db.utils import OperationalError


class HealthService:
    """Перевірка стану застосунку та БД."""

    @staticmethod
    def check_database() -> bool:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return True
        except OperationalError:
            return False

    @classmethod
    def status(cls) -> tuple[dict, int]:
        """Повертає (response_body, http_status)."""
        db_ok = cls.check_database()
        return (
            {
                "status": "ok" if db_ok else "error",
                "database": "ok" if db_ok else "unavailable",
            },
            200 if db_ok else 503,
        )
