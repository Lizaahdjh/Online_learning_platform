# Відповідність вимогам Етапів 1–7

## Етап 1. Ініціалізація проєкту та проєктування моделі даних (12 балів)

| Вимога | Де виконано |
|---|---|
| Git, структура, статичний аналіз і форматування, README | `.gitignore`, `.gitattributes`, `pyproject.toml` (Ruff, Black), `README.md` |
| Каркас запускається, endpoint стану | `config/views.py` / `config/health.py` → `GET /health/` (200 / 503) |
| Доменна модель (>= 3 сутності) та ER-діаграма | 10 моделей у `*/models.py`, `docs/er_diagram.md`, `docs/er-diagrama.svg` |
| СКБД, моделі, перша міграція | MySQL 8, `*/migrations/0001_initial.py`, `python manage.py migrate` |
| Репозиторний і сервісний шари | `repositories.py` та `services.py` у застосунках; ViewSet-и делегують логіку сервісам |

## Етап 2. Операції CRUD, зв'язки, N+1 та обробка помилок (13 балів)

| Вимога | Де виконано |
|---|---|
| CRUD для >= 2 ресурсів | `Course`, `Lesson`, `Enrollment` (`/api/courses/`, `/api/lessons/`, `/api/enrollments/`) |
| Зв'язки 1:N, вкладені дані | `Course → Lesson` (`CourseDetailSerializer`), `Lesson → LessonMaterial`, `POST /api/enrollments/course/{course_id}/` |
| N+1 усунено | `select_related`, `prefetch_related` і агрегації у репозиторіях; тести на кількість запитів |
| Пагінація, фільтрація, сортування | `config/pagination.py` (`max_page_size=100`), `django-filter`, `SafeSearchFilter`, `DeterministicOrderingFilter` (резервний ключ `id`) |
| Валідація, єдиний формат помилок, коди HTTP | Серіалізатори та `config/exceptions.py` (RFC 7807 з `traceId`): 400, 401, 403, 404, 409, 422, 500 без витоку stack trace |

## Етап 3. Документування, тестування та робота з файлами (14 балів)

| Вимога | Де виконано |
|---|---|
| Згенеровано специфікацію OpenAPI | `schema.yaml` (OpenAPI 3.0.3), генерація через `python manage.py spectacular --file schema.yaml` |
| Інтерактивний перегляд (Swagger UI) | `/api/docs/` (при `DEBUG=True`), `drf-spectacular` |
| Основні endpoints супроводжуються описами | `@extend_schema_view` / `@extend_schema` у ViewSet-ах |
| Інтеграційні тести ключових endpoints | `pytest` + `conftest.py` (фікстури `api`, `make_course`, `teacher`, `student`, `admin_api`) |
| Окрема тестова БД | `pytest-django` використовує окрему тестову БД (`test_<DB_NAME>`) та тимчасові медіафайли |
| Завантаження файлів із валідацією типу та розміру | `lessons/validators.py`, `LessonMaterialViewSet` (`.pdf`, `.mp4`, `.webm`, ліміт із `FILE_UPLOAD_MAX_SIZE_MB`) |
| Повернення файлів клієнту | Поле `file` у відповіді містить URL (`/media/lesson_materials/<filename>`) |

## Етап 4. Фонове опрацювання задач, зовнішні інтеграції та оптимізація (15 балів)

| Вимога | Де виконано |
|---|---|
| Конфігурація у змінних оточення (`dev`/`prod`), секрети поза кодом | `.env.example`, змінні середовища у `config/settings.py` |
| Фонове опрацювання без зовнішнього брокера | `config/background_jobs.py`, `config/background_worker.py`, `config/management/commands/runworker.py` (`POST /api/lessons/{id}/generate-description/`, `GET /jobs/{job_id}/`) |
| Зовнішній REST-сервіс із тайм-аутом, обробкою помилок і кешем | `config/llm_service.py`, `config/geocoding.py` + тести `config/test_external.py`, `config/test_llm.py` |
| Оптимізація запитів до БД та індекс | `courses/management/commands/seed_performance_data.py`, міграція `courses/migrations/0003_course_course_status_created_idx.py`, порівняння `EXPLAIN ANALYZE` |

## Етап 5. Автентифікація на основі веб-токенів (JWT) (17 балів)

| Вимога | Де виконано / перевірити |
|---|---|
| Реєстрація та вхід; хешування паролів | `users/` (`/auth/register/`, `/auth/login/`); перевірити активний хешер (`argon2` / `bcrypt` / Django password hashers) |
| Видача JWT та перевірка на захищених endpoints | `djangorestframework-simplejwt` (`Authorization: Bearer <access>`) |
| Пара `access` / `refresh`, оновлення, вихід і відкликання | `/auth/refresh/`, `/auth/logout/` (`token_blacklist` / ротація refresh-токенів) |

## Етап 6. Авторизація та захист від типових атак (17 балів)

| Вимога | Де виконано / перевірити |
|---|---|
| RBAC (`admin`, `teacher`, `student`), належність ресурсу, `401` vs `403` | `users/permissions.py` (`IsAdmin`, `IsTeacherOrAdmin`, `IsOwnerTeacherOrAdmin`, `IsStudent`) та перевірки у сервісах/пермішенах |
| Захист від CSRF / обґрунтування для API | Перевірити конфігурацію для Bearer vs Session/Cookie аутентифікації |
| CORS, заголовки безпеки, готовність до HTTPS | `django-cors-headers`, заголовки безпеки та налаштування `SECURE_*` у `config/settings.py` |

## Етап 7. Зовнішня автентифікація (OAuth), керування секретами та валідація (12 балів)

| Вимога | Де виконано / перевірити |
|---|---|
| Вхід через зовнішнього провайдера (Google / GitHub, authorization code flow) | Перевірити наявність реалізації та тестів OAuth-потоку |
| Секрети поза кодом, зберігання та ротація | Зафіксувати політику секретів і ротації ключів у документації |
| Посилена валідація, ліміти розміру, захист від mass assignment, безпечні помилки | Явні поля у серіалізаторах (заборона зміни `role`, `is_staff`, `is_superuser` користувачем), ліміти запитів/файлів, RFC 7807 без внутрішніх деталей |

## Свідомі рішення щодо цілісності даних і видалення

- Видалення курсу з активними/наявними записами студентів → `409 Conflict` (щоб не втратити записи слухачів).
- `ProtectedError` / `IntegrityError` (наприклад, видалення категорії або викладача з прив'язаними курсами через `PROTECT`, або дублікат `(student, course)` / `(student, lesson)`) → `409 Conflict` без розкриття деталей СУБД.
- Видалення курсу без записів каскадно (`CASCADE`) видаляє пов'язані уроки, матеріали й тести.