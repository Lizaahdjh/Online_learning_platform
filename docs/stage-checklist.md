# Відповідність вимогам Етапів 1–3

## Етап 1

| Вимога | Де виконано |
|---|---|
| Git, структура, статичний аналіз і форматування, README | `.gitignore`, `.gitattributes`, `pyproject.toml` (Ruff, Black), `README.md` |
| Каркас запускається, endpoint стану | `config/views.py` → `GET /health/` (200 / 503) |
| Доменна модель (>= 3 сутності) та ER-діаграма | 10 моделей у `*/models.py`, `docs/er_diagram.md`, `docs/er-diagrama.svg` |
| СКБД, моделі, перша міграція | MySQL 8, `*/migrations/0001_initial.py`, `python manage.py migrate` |
| Репозиторний і сервісний шари | `repositories.py` / `services.py` у кожному застосунку; ViewSet-и викликають лише сервіси |

## Етап 2

| Вимога | Де виконано |
|---|---|
| CRUD для >= 2 ресурсів | курси, уроки, записи (`/api/courses/`, `/api/lessons/`, `/api/enrollments/`) |
| Зв'язки 1:N, вкладені дані | курс → уроки (`CourseDetailSerializer`), урок → матеріали, `POST /api/enrollments/course/{id}/` |
| N+1 усунено | `select_related` / `prefetch_related` / `Count` у репозиторіях; тести на кількість запитів |
| Пагінація, фільтрація, сортування | `config/pagination.py` (макс. 100), `django-filter`, `SearchFilter`, `DeterministicOrderingFilter` (додає `id`) |
| Валідація, єдиний формат помилок, коди HTTP | серіалізатори + `config/exceptions.py` (RFC 7807): 400, 401, 404, 409, 422, 500 без деталей |

## Етап 3

| Вимога | Де виконано |
|---|---|
| Згенеровано специфікацію OpenAPI | `schema.yaml` (OpenAPI 3.0.3), `python manage.py spectacular --file schema.yaml` |
| Інтерактивний перегляд (Swagger UI) | `/api/docs/` (лише при `DEBUG=True`), `drf-spectacular` |
| Основні endpoints супроводжуються описами | `@extend_schema_view` у `CourseViewSet`, `LessonViewSet`, `LessonMaterialViewSet`, `EnrollmentViewSet` |
| Інтеграційні тести ключових endpoints | `pytest` + `conftest.py` (фікстури `api`, `make_course`, `teacher`, `student`, `admin_api`), 35 тестів |
| Окрема тестова БД | `pytest-django` створює `test_<DB_NAME>` |
| Завантаження файлів із валідацією типу та розміру | `lessons/validators.py` (`validate_lesson_material`), `LessonMaterialViewSet` |
| Повернення файлів клієнту | Поле `file` у відповіді містить URL (`http://127.0.0.1:8000/media/lesson_materials/<filename>`) |

## Свідомі рішення щодо видалення

- Видалення курсу із записами студентів → **409** (каскад мовчки знищив би записи).
- `ProtectedError` / `IntegrityError` (напр. курс посилається на категорію чи викладача з `PROTECT`) обробник перетворює на **409** без деталей СУБД.
- Видалення курсу без записів каскадно видаляє його уроки, матеріали й тести.