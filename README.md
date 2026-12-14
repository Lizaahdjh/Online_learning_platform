# Online Learning System

Інформаційна система для організації онлайн-навчання: створення курсів і уроків, розміщення навчальних матеріалів, відстеження прогресу здобувачів та проведення тестувань.

Проєкт **Online Learning Platform** реалізовано мовою **Python** з вебфреймворком
**Django**. Як альтернативу рекомендованому в курсі стеку C# / ASP.NET Core обрано
**Django + Django REST Framework**, які забезпечують реалізацію всіх необхідних
архітектурних і функціональних вимог.

---

## Зміст

1. [Технологічний стек](#технологічний-стек)
2. [Архітектура](#архітектура)
3. [Швидкий старт](#швидкий-старт)
4. [Ендпоінти API](#ендпоінти-api)
5. [Аутентифікація та RBAC](#аутентифікація-та-rbac)
6. [Обробка помилок (RFC 7807)](#обробка-помилок-rfc-7807)
7. [OpenAPI та Swagger UI](#openapi-та-swagger-ui)
8. [Завантаження файлів](#завантаження-файлів)
9. [Перевірка N+1](#перевірка-n1)
10. [Тестування та якість коду](#тестування-та-якість-коду)
11. [Структура проєкту](#структура-проєкту)
12. [Етапи розробки](#етапи-розробки)
13. [Доменна модель та ER-діаграма](#доменна-модель-та-er-діаграма)
14. [Плани на майбутнє](#плани-на-майбутнє)
15. [Ліцензія](#ліцензія)

---

## Технологічний стек

Проєкт **Online Learning Platform** реалізовано з використанням мови програмування
**Python** та вебфреймворку **Django**. Як альтернативу рекомендованому в курсі
стеку C# / ASP.NET Core обрано **Django** та **Django REST Framework**, які
забезпечують реалізацію всіх необхідних архітектурних і функціональних вимог.

### Основні технології

| Технологія | Версія | Призначення |
|---|---|---|
| Python | 3.13.5 | Основна мова програмування |
| Django | 5.2.19 (LTS) | Серверний вебфреймворк |
| Django REST Framework | 3.18.0 | Розробка REST API |
| MySQL | 8.0.46 | Система керування базами даних |
| mysqlclient | 2.3.2 | Драйвер підключення до MySQL |
| Django ORM | Вбудований | Об'єктно-реляційне відображення |
| drf-spectacular | 0.30.0 | Генерація документації OpenAPI |
| Swagger UI | — | Інтерактивна документація API |
| pytest | 9.2.0 | Автоматизоване тестування |
| pytest-django | 4.14.0 | Тестування Django-застосунку |
| django-filter | 23.5 | Фільтрація колекцій |
| Black | 26.10.1 | Форматування коду |
| Ruff | 0.17.6 | Статичний аналіз коду |

---

## Архітектура

Застосунок побудований за принципами **Clean Architecture** — багатошарової організації з чітким розподілом відповідальності. Запит проходить через такі шари:

```text
View (ViewSet) → Service → Repository → Model / MySQL
     HTTP          бізнес-       запити до       схема даних
     DTO           правила       бази даних      та зв'язки
```

### Призначення шарів

- **View (`views.py`, `serializers.py`)** — приймає HTTP-запит, перевіряє та серіалізує дані, повертає HTTP-відповідь. Не містить логіки побудови запитів до ORM.
- **Service (`services.py`)** — реалізує бізнес-правила та доменні винятки. Наприклад, записатися можна лише на опублікований курс. Сервісний шар не залежить від HTTP-статусів.
- **Repository (`repositories.py`)** — централізує запити до бази даних, зокрема `select_related`, `prefetch_related` та `annotate`. Це дає змогу контролювати кількість SQL-запитів і уникати проблеми N+1.
- **Model (`models.py`)** — описує структуру даних, зв'язки та обмеження бази даних.

Помилки API повертаються в єдиному форматі **RFC 7807 (Problem Details)**: `type`, `title`, `status`, `detail`, `instance`, `traceId`, `invalid_params`.

---

## Швидкий старт

### 1. Клонування репозиторію та створення віртуального середовища

Клонуйте репозиторій і перейдіть до папки проєкту:

```bash
git clone https://github.com/Lizaahdjh/Online_learning_platform.git
cd Online_learning_platform
```

Створіть віртуальне середовище:

```bash
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

**Linux / macOS:**

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

### 2. Налаштування змінних середовища

Скопіюйте `.env.example` у `.env` та заповніть параметри підключення:

```env
DJANGO_SECRET_KEY=your-secret-key-here
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=online_learning
DB_USER=online_learning_user
DB_PASSWORD=your-db-password
DB_HOST=127.0.0.1
DB_PORT=3306

FILE_UPLOAD_MAX_SIZE_MB=50
```

Згенерувати секретний ключ Django можна командою:

```powershell
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

**Важливо:** файл `.env` містить секретні дані. Не додавайте його до Git-репозиторію. Для налаштування використовуйте `.env.example`, у якому наведені лише приклади значень.

### 3. Створення бази даних MySQL

Створіть базу даних через MySQL Workbench або командний рядок MySQL:

```sql
CREATE DATABASE online_learning
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;
```

За потреби надайте права окремому користувачу бази даних:

```sql
GRANT ALL PRIVILEGES ON `online_learning`.* TO 'online_learning_user'@'%';
GRANT ALL PRIVILEGES ON `test\_%`.* TO 'online_learning_user'@'%';
FLUSH PRIVILEGES;
```


### 4. Виконання міграцій і запуск сервера

У кореневій папці проєкту виконайте:

```bash
python manage.py check
python manage.py showmigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py spectacular --file schema.yaml
python -m pytest
python manage.py runserver
```

Після запуску сервер буде доступний за адресою `http://127.0.0.1:8000/`.

## Пояснення тестової бази даних

`pytest-django` створює окрему тестову базу даних на основі налаштування `DATABASES`.
Для MySQL користувач бази повинен мати право створювати та видаляти тестову БД.
Тестові файли зберігаються у тимчасовому каталозі та не повинні потрапляти
до робочої папки `media/`.


### 5. Перевірка роботи

| URL | Призначення |
|---|---|
| `http://127.0.0.1:8000/health/` | Перевірка стану застосунку та підключення до БД |
| `http://127.0.0.1:8000/api/docs/` | Swagger UI (OpenAPI) |
| `http://127.0.0.1:8000/api/schema/` | OpenAPI-схема у форматі JSON/YAML |
| `http://127.0.0.1:8000/admin/` | Адміністративна панель Django |

Ендпоінт `/health/` повертає HTTP 200 та статус `ok`, якщо застосунок і база даних доступні. Якщо база даних недоступна, повертається HTTP 503.

---

## Ендпоінти API

### Курси — `/api/courses/`

| Метод | URL | Опис |
|---|---|---|
| GET | `/api/courses/` | Отримати список курсів із пагінацією, фільтрами, пошуком і сортуванням |
| POST | `/api/courses/` | Створити курс (лише teacher/admin) |
| GET | `/api/courses/{id}/` | Отримати курс разом з уроками |
| PUT / PATCH | `/api/courses/{id}/` | Змінити курс (власник-викладач або admin) |
| DELETE | `/api/courses/{id}/` | Видалити курс; повертає 409, якщо є записи студентів |
| POST | `/api/courses/{id}/publish/` | Опублікувати курс; 422 без уроків, 409 якщо курс уже опублікований |

Параметри списку курсів:

- `page`, `page_size` — номер сторінки та кількість елементів (1–100);
- `search` — пошук;
- `ordering` — сортування за `created_at`, `price`, `duration_hours`, `title`; префікс `-` задає спадання;
- `category`, `teacher`, `level`, `status` — фільтри;
- `min_price`, `max_price`, `min_duration`, `created_after` — додаткові фільтри.

### Уроки — `/api/lessons/`

| Метод | URL | Опис |
|---|---|---|
| GET | `/api/lessons/` | Список уроків; підтримуються параметри `course`, `lesson_type`, `is_published` |
| POST | `/api/lessons/` | Створити урок (лише teacher/admin) |
| GET | `/api/lessons/{id}/` | Отримати урок із матеріалами |
| PUT / PATCH | `/api/lessons/{id}/` | Змінити урок (власник-викладач або admin) |
| DELETE | `/api/lessons/{id}/` | Видалити урок (власник-викладач або admin) |

## Матеріали уроків (`/api/lesson-materials/`)

API для роботи з файлами навчальних матеріалів:

| Метод | URL | Опис |
|---|---|---|
| `GET` | `/api/lesson-materials/` | Отримати список файлів (`?lesson=`) |
| `POST` | `/api/lesson-materials/` | Завантажити файл (`multipart/form-data`) |
| `GET` | `/api/lesson-materials/{id}/` | Отримати метадані файлу |
| `DELETE` | `/api/lesson-materials/{id}/` | Видалити файл |

**Обмеження завантаження:**
- Дозволені розширення: `.pdf`, `.mp4`, `.webm`.
- Максимальний розмір файлу: **50 MB**.
- MIME-тип перевіряється через `content_type`.

Завантаження реалізовано за допомогою `LessonMaterialViewSet` та `MultiPartParser`. Валідація типу й розміру файлів знаходиться у `lessons/validators.py`.

Файли зберігаються в каталозі `media/lesson_materials/` і доступні за URL:

```text
http://127.0.0.1:8000/media/lesson_materials/<filename>
```

### Записи на курси — `/api/enrollments/`

| Метод | URL | Опис |
|---|---|---|
| GET | `/api/enrollments/` | Список записів: student бачить власні, teacher — записи на свої курси, admin — усі |
| POST | `/api/enrollments/` | Створити запис (admin або teacher для власного курсу) |
| PATCH | `/api/enrollments/{id}/` | Змінити статус запису |
| POST | `/api/enrollments/course/{course_id}/` | Записати поточного користувача на курс (лише student) |

---

## Аутентифікація та RBAC

На поточному етапі, до впровадження JWT, використовуються **Basic Authentication** та **Session Authentication**.

У Swagger UI натисніть **Authorize** та введіть облікові дані суперкористувача. Запит на захищений ресурс без авторизації повертає HTTP 401.

> Basic Authentication передає облікові дані в кожному запиті. Використовуйте цей механізм лише локально або через захищене HTTPS-з'єднання.

### Ролі та права доступу

| Роль | Можливості |
|---|---|
| `admin` | Повний доступ до CRUD-операцій усіх ресурсів, перегляд усіх записів |
| `teacher` | Створення та редагування власних курсів і уроків; перегляд записів на власні курси |
| `student` | Перегляд опублікованих курсів, запис на курси, перегляд лише власних записів |

Перевірки прав доступу реалізовані в `users/permissions.py`:

- `IsAdmin`;
- `IsTeacherOrAdmin`;
- `IsOwnerTeacherOrAdmin`;
- `IsStudent`.

---

## Обробка помилок (RFC 7807)

Усі помилки API повертаються у стандартизованому форматі **RFC 7807 — Problem Details**.

Приклад відповіді:

```json
{
  "type": "about:blank",
  "title": "Помилка валідації",
  "status": 400,
  "instance": "/api/courses/",
  "traceId": "0b0b6c1e-...",
  "detail": "Помилка валідації вхідних даних.",
  "invalid_params": [
    {
      "name": "title",
      "reason": ["This field may not be blank."]
    }
  ]
}
```
---

## HTTP-статуси

| Код | Значення |
|---|---|
| 400 Bad Request | Помилка валідації вхідних даних |
| 401 Unauthorized | Користувач не автентифікований |
| 403 Forbidden | Недостатньо прав доступу (RBAC) |
| 404 Not Found | Ресурс не знайдено |
| 409 Conflict | Конфлікт стану, наприклад повторний запис на курс |
| 422 Unprocessable Entity | Бізнес-правило не дозволяє виконати операцію |
| 500 Internal Server Error | Неочікувана помилка; stack trace клієнту не передається |

Обробник реалізований у `config/exceptions.py` (`rfc7807_exception_handler`) разом із доменними винятками:

- `DomainException`;
- `NotFoundException`;
- `ConflictException`;
- `UnprocessableException`.

---

## OpenAPI та Swagger UI

Документація API автоматично генерується за специфікацією **OpenAPI 3.0.3** за допомогою бібліотеки `drf-spectacular`.

Для створення YAML-файлу специфікації виконайте:

```powershell
python manage.py spectacular --file schema.yaml
```

Файл `schema.yaml` є контрактом API. Його можна зберігати в Git, використовувати для генерації клієнтів і створення контрактних тестів.

Якщо `DEBUG=True`, доступні такі адреси:

- **Swagger UI:** http://127.0.0.1:8000/api/docs/
- **OpenAPI schema:** http://127.0.0.1:8000/api/schema/

Описи endpoints додаються за допомогою декоратора `@extend_schema_view` у ViewSets.

---

## Завантаження файлів

Завантаження навчальних матеріалів реалізовано через `LessonMaterialViewSet` із використанням `MultiPartParser`.

Валідація типу та розміру файлів виконується у `lessons/validators.py`.

**Обмеження завантаження:**
- **Дозволені розширення:** `.pdf`, `.mp4`, `.webm`.
- **Максимальний розмір:** 50 MB.
- **MIME-тип:** перевіряється через `content_type`.

Файли зберігаються в каталозі `media/lesson_materials/` і доступні за URL:

```text
http://127.0.0.1:8000/media/lesson_materials/<filename>
```

---

## Перевірка N+1

Для контролю SQL-запитів увімкніть режим налагодження та логування SQL.

**Windows (PowerShell):**

```powershell
$env:DJANGO_LOG_SQL = "True"
python manage.py runserver
```

За описаною конфігурацією:

- `/api/courses/` виконує 2 запити: `COUNT` і отримання сторінки — незалежно від кількості курсів;
- `/api/courses/{id}/` виконує 2 запити: отримання курсу та його уроків.

Автоматичні тести:

- `test_course_list_num_queries` — перевіряє виконання рівно двох запитів;
- `test_naive_loop_is_n_plus_one` — демонструє проблему N+1 у варіанті без оптимізації запитів.

Для оптимізації використовуються `select_related`, `prefetch_related` та `annotate` у репозиторному шарі.

---

## Тестування та якість коду

### Запуск тестів

```bash
python -m pytest
```

Детальний вивід:

```bash
python -m pytest -v
```

Тести лише для застосунку `courses`:

```bash
python -m pytest courses/
```

Тести працюють із MySQL. `pytest-django` створює окрему тестову базу даних із назвою `test_<DB_NAME>`.

Для користувача MySQL, який не має адміністративних прав, надайте доступ до тестової бази:

```sql
GRANT ALL PRIVILEGES ON `test\_%`.* TO 'online_learning_user'@'%';
```

### Перевірка якості коду

Статичний аналіз Ruff:

```bash
python -m ruff check .
```

Перевірка форматування Black:

```bash
python -m black --check .
```

Автоматичне форматування:

```bash
python -m black .
```

---

## Структура проєкту

```text
online_learning_django/
│
├── config/                          # Налаштування, URL, health, RFC 7807
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── settings.py                  # Конфігурація (MySQL, DRF, LOGGING)
│   ├── urls.py                      # Маршрутизація + Swagger
│   ├── views.py                     # health_check
│   ├── exceptions.py                # RFC 7807 + доменні винятки
│   ├── filters.py                   # SafeSearchFilter, DeterministicOrderingFilter
│   ├── mixins.py                    # ReadAfterWriteMixin
│   └── pagination.py                # StandardPagination (max_page_size=100)
│
├── users/                           # Кастомний User + ролі
│   ├── models.py                    # User (admin/teacher/student)
│   ├── admin.py
│   ├── permissions.py               # RBAC: IsAdmin, IsTeacherOrAdmin, ...
│   ├── repositories.py
│   ├── tests.py
│   ├── views.py
│   └── migrations/
│       └── 0001_initial.py
│
├── courses/                         # Course, Category
│   ├── models.py
│   ├── serializers.py
│   ├── views.py                     # CourseViewSet + RBAC
│   ├── repositories.py
│   ├── services.py
│   ├── exceptions.py
│   ├── filters.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── lessons/                         # Lesson, LessonMaterial
│   ├── models.py
│   ├── serializers.py
│   ├── views.py                     # LessonViewSet, LessonMaterialViewSet
│   ├── repositories.py
│   ├── services.py
│   ├── exceptions.py
│   ├── validators.py                # Валідація файлів (тип, розмір)
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── enrollments/                     # Enrollment
│   ├── models.py                    # UniqueConstraint (student, course)
│   ├── serializers.py
│   ├── views.py                     # EnrollmentViewSet + вкладений endpoint
│   ├── repositories.py
│   ├── services.py
│   ├── exceptions.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── learning_progress/               # LessonProgress
│   ├── models.py                    # UniqueConstraint (student, lesson)
│   ├── views.py
│   ├── repositories.py
│   ├── services.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── quizzes/                         # Quiz, Question, QuizAttempt
│   ├── models.py
│   ├── views.py
│   ├── repositories.py
│   ├── services.py
│   ├── exceptions.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── docs/                            # Документація
│   ├── er_diagram.md                # ER-діаграма (Mermaid)
│   ├── er-diagrama.svg              # ER-діаграма (SVG)
│   └── stage-1-3-checklist.md       # Відповідність вимогам Етапів 1–3
│
├── .env                             # Локальні змінні (НЕ в Git)
├── .env.example                     # Шаблон
├── .gitignore
├── .gitattributes
├── conftest.py                      # Спільні фікстури pytest
├── manage.py
├── pyproject.toml                   # Ruff + Black
├── pytest.ini                       # pytest + pytest-django
├── requirements.txt                 # Прод-залежності
├── requirements-dev.txt             # Прод + dev (ruff, black, pytest)
├── schema.yaml                      # Згенерований OpenAPI-контракт
└── README.md                        # Цей файл
```

> Дерево відображає структуру, наведену в документації проєкту. Якщо фактичний склад файлів у репозиторії відрізняється, синхронізуйте цей розділ із поточною структурою.

---

## Етапи розробки

### Етап 1. Ініціалізація проєкту та проєктування моделі даних — 12 балів

- [x] Створено Git-репозиторій, `.gitignore`, `pyproject.toml` (Ruff + Black).
- [x] Підготовлено каркас проєкту; локальний запуск і `/health/`.
- [x] Спроєктовано доменну модель із 10 сутностей.
- [x] Створено ER-діаграму (`docs/er_diagram.md`).
- [x] Налаштовано MySQL, міграції, репозиторний і сервісний шари.

### Етап 2. CRUD, зв'язки, N+1 та обробка помилок — 13 балів

- [x] Реалізовано CRUD для `Course`, `Lesson`, `Enrollment`.
- [x] Реалізовано зв'язки 1:N, зокрема `Course → Lesson` і `Course → Enrollment`, та вкладені дані.
- [x] Оптимізовано запити за допомогою `select_related`, `prefetch_related`, `annotate`.
- [x] Додано пагінацію (1–100), фільтрацію, сортування та пошук.
- [x] Реалізовано валідацію, RFC 7807 та відповідні HTTP-коди.
- [x] Додано Swagger UI (`/api/docs/`).
- [x] Реалізовано DTO для списку та детальної інформації про курс (`CourseListSerializer`, `CourseDetailSerializer`).
- [x] Додано детерміноване сортування з `id` як резервним критерієм.
- [x] Реалізовано вкладений endpoint `POST /api/enrollments/course/{id}/`.
- [x] Реалізовано перевірки даних у серіалізаторах.
- [x] Додано бізнес-правила та багатопольову валідацію.
- [x] Створено доменні винятки: `DomainException`, `NotFoundException`, `ConflictException`, `UnprocessableException`.
- [x] Реалізовано глобальний обробник RFC 7807 із `traceId`.
- [x] Передбачено приховування stack trace від клієнта.

## Етап 3.

- [x] OpenAPI 3.0.3: файл `schema.yaml` генерується без warnings.
- [x] Swagger UI з описами всіх endpoints через `@extend_schema_view`.
- [x] Інтеграційні тести: **35 passed** (`pytest`).
- [x] Завантаження файлів через `LessonMaterialViewSet`.
- [x] Валідація типу та розміру файлів.
- [x] Повернення URL файлів у відповідях API.
- [x] Збереження завантажених файлів у каталозі `media/`.

## Етап 4: Фонові задачі, зовнішні API та оптимізація

### Фонові задачі

- **Черга:** `config/background_jobs.py` — `BackgroundTaskQueue` (100 задач, `put_nowait` для неблокування).
- **Worker:** `config/background_worker.py` — запускається лише при `RUN_MAIN=="true"`.
- **Endpoint:** `POST /api/lessons/{id}/generate-description/` → `202 Accepted` з `job_id`.
- **Статус:** `GET /jobs/{job_id}/` → `{"status": "pending"|"processing"|"done"|"failed"}`.

### Зовнішні API

- **Nominatim:** `config/geocoding.py` — кеш 60/10 хв, тайм-аут 5 с.
- **LLM (Gemini):** `config/llm_service.py` — OpenAI-сумісний, кеш 1 год, тайм-аут 15 с, `mock` і `openai_compat`.

### Оптимізація БД

**До індексу:**
```sql
EXPLAIN ANALYZE
SELECT id FROM courses_course
WHERE status = 'published' AND price >= 5000
ORDER BY created_at DESC, id DESC
LIMIT 20;
```
---

## Наступні етапи розробки

| Етап | Заплановані роботи | Статус |
|---|---|---|
| Етап 5 | JWT із парою токенів Access + Refresh | ⏳ Заплановано |
| Етап 6+ | WebSocket, Django Channels, відеохостинг, AI-перевірка відповідей, мікросервіс прогресу | ⏳ Заплановано |

---

## Доменна модель та ER-діаграма

Доменна модель містить 10 основних сутностей:

| Сутність | Призначення |
|---|---|
| `User` | Користувач системи з роллю admin, teacher або student |
| `Category` | Категорія навчальних курсів |
| `Course` | Навчальний курс |
| `Lesson` | Урок курсу (text / video) |
| `LessonMaterial` | Матеріал уроку, наприклад PDF або відео |
| `Enrollment` | Запис студента на курс |
| `LessonProgress` | Прогрес проходження уроку |
| `Quiz` | Тест до уроку |
| `Question` | Питання тесту |
| `QuizAttempt` | Спроба проходження тесту |

Повна ER-діаграма у форматі Mermaid міститься у файлі [`docs/er_diagram.md`](docs/er_diagram.md).
SVG-версія: у файлі [`docs/er-diagrama.svg`](docs/er-diagrama.svg).
---

## Плани на майбутнє

Подальший розвиток платформи передбачає такі можливості:

- **JWT-автентифікація** — використання `djangorestframework-simplejwt` для access і refresh токенів.
- **Повноцінний RBAC** — розмежування прав доступу для адміністраторів, викладачів і студентів.
- **Реальний час** — інтеграція Django Channels та WebSocket для відображення online-статусу й надсилання сповіщень про нові матеріали та оцінки.
- **Відеохостинг** — інтеграція із зовнішніми сервісами, наприклад Vimeo або S3 + CloudFront.
- **AI-перевірка відкритих відповідей** — використання OpenAI API або Hugging Face (`sentence-transformers`).
- **Мікросервіс прогресу** — окремий сервіс для обліку навчального прогресу та видачі сертифікатів.
- **Моніторинг** — використання Prometheus і Grafana для відстеження стану системи.
- **Docker** — створення `docker-compose.yml` для спрощення локального запуску та розгортання проєкту.
---

## Ліцензія

Навчальний проєкт (семестр 7).


## Автентифікація та RBAC (JWT)

- `POST /auth/register/` — реєстрація користувача з роллю `student` (хешування паролів через `bcrypt`).
- `POST /auth/login/` — вхід, видача пари токенів `access` і `refresh`.
- `POST /auth/refresh/` — оновлення пари токенів за `refresh`-токеном.
- `POST /auth/logout/` — вихід із системи та відкликання `refresh`-токена (`token_blacklist`).
- `GET /auth/me/` — інформація про поточного користувача.
- `PUT/DELETE /users/<user_id>/roles/teacher/` — призначення/відкликання ролі `teacher` адміністратором.

Для захищених запитів передавайте заголовок `Authorization: Bearer <access>`.

## Відповідність

| Вимога варіанта | Стан | Де реалізовано |
|---|---|---|
| User (admin/teacher/student) | ✅ | `users/models.py`, `users/permissions.py` |
| Course, Lesson, Enrollment, Progress, Quiz | ✅ | `courses/`, `lessons/`, `enrollments/`, `learning_progress/`, `quizzes/` |
| Відео/PDF у сховищі | ✅ (локальне `media/`) | `lessons/validators.py`, `LessonMaterialViewSet` |
| Зовнішній відео-хостинг/конвертація | ⏳ Етап 6 | `config/video_service.py` (план) |
| Real-time: online-статус, сповіщення | ⏳ Етап 6 | Django Channels (план) |
| Мікросервіс прогресу/сертифікатів | ⏳ Етап 6 | окремий сервіс (план) |
| ШІ: перевірка відкритих відповідей / підказки | ⚠️ Частково | `config/llm_service.py` (генерація опису); `grade_open_answer` — у планах |
