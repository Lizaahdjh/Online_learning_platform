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

---

### Основні технології

| Технологія | Версія / Пакет | Призначення |
|---|---|---|
| Python | 3.13.5 | Основна мова програмування |
| Django | 5.2.19 (LTS) | Серверний вебфреймворк |
| Django REST Framework | 3.18.3 | Розробка REST API |
| djangorestframework-simplejwt | >= 5.5 | JWT-автентифікація (`access` / `refresh`) |
| MySQL | 8.0.46 | Система керування базами даних |
| mysqlclient | 2.3.2 | Драйвер підключення до MySQL |
| Django ORM | Вбудований | Об'єктно-реляційне відображення |
| drf-spectacular | 0.30.0 | Генерація документації OpenAPI |
| Swagger UI | — | Інтерактивна документація API |
| django-cors-headers | 4.9.0 | Налаштування політики CORS |
| django-filter | 23.5 | Фільтрація колекцій |
| pytest / pytest-django / pytest-cov | 9.2.0 / 4.14.0 / 4.1.0 | Автоматизоване тестування та покриття |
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

## Приклади HTTP-запитів

У папці `examples/` зібрано приклади payload-файлів для ручного тестування API:

| Файл | Призначення |
|---|---|
| `register.json` | Реєстрація (student) |
| `register_hacker.json` | Спроба mass assignment (`role: admin`) — роль ігнорується |
| `login.json` | Вхід (правильний пароль) |
| `login_wrong.json` | Вхід (неправильний пароль) → 401 |
| `refresh.json` | Оновлення пари токенів |
| `logout.json` | Вихід (refresh у тілі) |
| `body.json` | Приклад тіла для створення курсу |
| `lesson.json` | Приклад тіла для створення уроку |

**Приклад:**
```bash
curl -X POST http://127.0.0.1:8000/auth/register/ \
  -H "Content-Type: application/json" \
  -d @examples/register.json
```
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

### Основний режим — JWT (Bearer)
- `POST /auth/register/` — реєстрація (роль `student`, поле `role` ігнорується).
- `POST /auth/login/` — вхід, пара `access` + `refresh`; claims: `sub`, `email`, `role`, `authority`, `first_name`, `last_name`, `iss=online_learning`, `iat`, `exp`, `jti`.
- `POST /auth/refresh/` — ротація пари; старий refresh → blacklist; повторний → 401.
- `POST /auth/logout/` — access (Bearer) + refresh у тілі; **204**; ідемпотентний.
- `GET /auth/me/` — поточний користувач.
- `PUT/DELETE /users/<id>/roles/teacher/` — адміністратор призначає/відкликає `teacher`.

Для захищених запитів: `Authorization: Bearer <access>`.

### BasicAuthentication — лише для Swagger UI
`BasicAuthentication` залишено в `DEFAULT_AUTHENTICATION_CLASSES` **виключно** для
Swagger UI (`/api/docs/`), щоб можна було тестувати захищені endpoints через
`Authorize` → Basic Auth (ввести `username` + `password` суперкористувача).

**У production:**
- `BasicAuthentication` передає пароль у **кожному** запиті (base64) — тому
  використовуйте **лише** через HTTPS.
- Для реальних клієнтів (SPA, mobile, CLI) — **лише** `Bearer JWT`.
- Якщо Basic не потрібен у prod — приберіть його з
  `DEFAULT_AUTHENTICATION_CLASSES` (або вимкніть Swagger).

`SessionAuthentication` **прибрано** — API не використовує cookie-сесії.

### CSRF

### Чому CSRF не застосовний до API
API використовує **Bearer-токен** у заголовку `Authorization`, який клієнт додає
явно (JavaScript / HTTP-клієнт). Браузер **не надсилає** його автоматично на
сторонні запити, тому CSRF-атака не може використати облікові дані користувача.

`SessionAuthentication` прибрано з `DEFAULT_AUTHENTICATION_CLASSES`.
`CsrfViewMiddleware` залишається лише для Django Admin (session + cookie),
де CSRF **застосовний**.

### CSRF там, де він застосовний (Django Admin)
- `CsrfViewMiddleware` у `MIDDLEWARE` (після `CommonMiddleware`).
- Форми Admin містять `{% csrf_token %}` → приховане поле `csrfmiddlewaretoken`.
- POST без токена → **403 Forbidden**.
- `SESSION_COOKIE_SAMESITE = "Lax"` (за замовчуванням у Django).

### SameSite
- `Strict` — кукі не надсилається з іншого site.
- `Lax` (за замовчуванням) — дозволяє GET-переходи, блокує POST зі сторонніх форм.
- `None` — потребує `Secure`.
- **SameSite не замінює** CSRF-токен: якщо атакуючий і сайт на одному `site`
  (різні порти) — кукі все одно надсилається.

### Що CSRF-захист НЕ робить
- Не перевіряє згоду користувача.
- Не замінює авторизацію (RBAC).
- Не робить форму одноразовою (повторний POST — окреме бізнес-правило).
- Не захищає від XSS (потрібні окремі заходи — `escape()`, CSP).

### Демо 
Окремий застосунок `csrf_demo/` (лише при `DEBUG=True` або `pytest`) показує:
- `GET /csrf-demo/` — форма з CSRF-токеном (безпечна).
- `POST /csrf-demo/safe/register/` — `@csrf_protect`, без токена → 403.
- `POST /csrf-demo/unsafe/register/` — `@csrf_exempt`, без токена → 200 (вразливість).
- `GET /csrf-demo/attacker/` — стороння сторінка з формами на `/safe/` і `/unsafe/`.
- `GET /csrf-demo/reset/` — скинути лічильник.

### Тести
- `config/test_csrf.py` — 7 тестів (JWT без CSRF → OK; Admin без CSRF → 403; з CSRF → 200/302; middleware; SessionAuthentication прибрано).
- `csrf_demo/tests.py` — 6 тестів (форма, unsafe/safe, attacker, reset).
- Використовується `Client(enforce_csrf_checks=True)` для перевірки CSRF (за замовчуванням Django test client вимикає перевірку).

### HSTS Preload
`SECURE_HSTS_PRELOAD = True` — свідоме рішення для повної відповідності
`check --deploy`. HSTS preload — незворотний крок: після подання до
браузерного preload-списку прибрати сайт дуже важко. Для навчального
проєкту preload увімкнено, щоб `check --deploy` був чистий (0 issues).
У реальному prod перед увімкненням preload переконайтеся, що сайт
працює через HTTPS на всіх піддоменах і готовий до незворотного кроку.

## CORS, HTTPS і захисні заголовки

### CORS
`django-cors-headers`; `CORS_ALLOWED_ORIGINS` — білий список;
`CorsMiddleware` **перед** `SessionMiddleware` і `CommonMiddleware`;
`CORS_ALLOW_CREDENTIALS = False` (для pure-JWT);
`CORS_ALLOW_HEADERS` містить `authorization`, `content-type`, `x-csrftoken`,
`x-requested-with`, `x-demo` (для preflight-демо).

### HTTPS
`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` — при
`DJANGO_ENV=production` або `ENABLE_HTTPS_REDIRECT=1`. HSTS поступово.
`python manage.py check --deploy` — 0 issues (prod).

### Захисні заголовки
- `SECURE_CONTENT_TYPE_NOSNIFF = True` → `X-Content-Type-Options: nosniff`.
- `X_FRAME_OPTIONS = "DENY"` → `X-Frame-Options: DENY`.
- `SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"` → `Referrer-Policy: strict-origin-when-cross-origin`.

### Демо
- `python manage.py runserver` → API на `http://127.0.0.1:8000`.
- `python cors_demo/serve.py` → сторінка на `http://127.0.0.1:3000` (дозволений) і `3001` (недозволений).
- `GET /cors-demo/` — HTML-сторінка з кнопками «Перевірити сервер», «Отримати курси», «Отримати курси із X-Demo».
- `GET /cors-demo/stub/` — мінімальна сторінка для тестів.

### Тести
- `config/test_cors.py` — 11 тестів (allowed/blocked origin, preflight, headers, HTTPS, settings).
- `cors_demo/tests.py` — 2 тести (HTML-сторінка, stub).

---

### Ролі та права доступу

| Роль | Можливості |
|---|---|
| `admin` | Повний доступ до CRUD-операцій усіх ресурсів, перегляд усіх записів |
| `teacher` | Створення та редагування власних курсів і уроків; перегляд записів на власні курси |
| `student` | Перегляд опублікованих курсів, запис на курси, перегляд лише власних записів |

Перевірки прав доступу реалізовані в `users/permissions.py`: `IsAdmin`, `IsTeacherOrAdmin`, `IsOwnerTeacherOrAdmin`, `IsStudent`.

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
├── config/                          # Налаштування, URL, health, RFC 7807, фонові задачі, зовнішні сервіси
│   ├── management/                  # Management-команди проєкту
│   │   └── commands/                # Кастомні команди manage.py
│   │       ├── __init__.py          # Пакет команд
│   │       └── runworker.py         # Команда запуску фонового воркера
│   ├── migrations/                  # Міграції застосунку config
│   ├── __init__.py                  # Ініціалізація пакета config
│   ├── apps.py                      # Конфігурація Django-застосунку config
│   ├── asgi.py                      # ASGI-точка входу
│   ├── background_jobs.py           # Черга фонових задач (BackgroundTaskQueue)
│   ├── background_worker.py         # Фоновий виконавець задач
│   ├── exceptions.py                # Глобальний обробник помилок (RFC 7807) та доменні винятки
│   ├── filters.py                   # Безпечний пошук та детерміноване сортування
│   ├── geocoding.py                 # Інтеграція сервісу геокодування з кешем і тайм-аутом
│   ├── health.py                    # Перевірка стану застосунку та БД
│   ├── llm_service.py               # Інтеграція LLM-сервісу з кешем і тайм-аутом
│   ├── mixins.py                    # Міксини для views/серіалізаторів (напр., ReadAfterWriteMixin)
│   ├── models.py                    # Допоміжні/системні моделі конфігурації
│   ├── options.py                   # Конфігураційні опції та константи
│   ├── pagination.py                # Пагінація відповідей API
│   ├── settings.py                  # Основні налаштування Django, БД, DRF, JWT та логування
│   ├── test_background_jobs.py      # Тести фонової черги та воркера
│   ├── test_external.py             # Тести зовнішніх інтеграцій
│   ├── test_llm.py                  # Тести LLM-сервісу
│   ├── tests.py                     # Базові тести конфігурації та health-check
│   ├── urls.py                      # Головна маршрутизація URL та Swagger/OpenAPI
│   ├── views.py                     # Контролери/представлення системних endpoints
│   ├── wsgi.py                      # WSGI-точка входу
│   └── xss_demo.py                  # Демонстрація/перевірка сценаріїв XSS
│
├── users/                           # Кастомний User, ролі, права доступу, JWT/auth
│   ├── migrations/                  # Міграції моделі користувача
│   │   ├── __init__.py              # Пакет міграцій users
│   │   └── 0001_initial.py          # Початкова міграція користувачів
│   ├── __init__.py                  # Ініціалізація пакета users
│   ├── admin.py                     # Реєстрація моделі User в адмінпанелі
│   ├── apps.py                      # Конфігурація застосунку users
│   ├── authorities.py               # Логіка повноважень та ролей користувачів
│   ├── models.py                    # Модель User (admin, teacher, student)
│   ├── password_hasher.py           # Налаштування/обгортка хешування паролів
│   ├── permissions.py               # RBAC-пермішени доступу
│   ├── repositories.py              # Репозиторний шар доступу до даних користувачів
│   ├── serializers.py               # Серіалізатори реєстрації, профілю та ролей
│   ├── services.py                  # Бізнес-логіка автентифікації та керування ролями
│   ├── tests.py                     # Тести користувачів, автентифікації та RBAC
│   ├── validators.py                # Валідатори полів користувача
│   └── views.py                     # Endpoints автентифікації та керування користувачами/ролями
│
├── courses/                         # Category, Course, валідатори, фільтри, індекс 0003, seed_performance_data
│   ├── management/                  # Management-команди курсів
│   │   └── commands/                # Кастомні команди для courses
│   │       └── seed_performance_data.py # Генерація тестових даних для перевірки продуктивності
│   ├── migrations/                  # Міграції моделей курсів і категорій
│   │   ├── __init__.py              # Пакет міграцій courses
│   │   ├── 0001_initial.py          # Початкова схема Category та Course
│   │   ├── 0002_course_latitude_course_location_course_longitude_and_more.py # Додаткові поля курсу та локації
│   │   └── 0003_course_course_status_created_idx.py # Індекс для оптимізації вибірки курсів
│   ├── __init__.py                  # Ініціалізація пакета courses
│   ├── admin.py                     # Адміністрування категорій і курсів
│   ├── apps.py                      # Конфігурація застосунку courses
│   ├── exceptions.py                # Доменні винятки курсів
│   ├── filters.py                   # Фільтри каталогу курсів
│   ├── models.py                    # Моделі Category та Course
│   ├── repositories.py              # Запити до БД для курсів та оптимізація (N+1)
│   ├── serializers.py               # Read/Write DTO-серіалізатори курсів
│   ├── services.py                  # Бізнес-правила створення, публікації та видалення курсів
│   ├── test_injection.py            # Тести захищеності від ін'єкцій
│   ├── test_xss.py                  # Тести захищеності від XSS
│   ├── tests.py                     # Інтеграційні та unit-тести курсів
│   ├── validators.py                # Валідація даних та обкладинок курсів
│   └── views.py                     # CourseViewSet та пов'язані endpoints
│
├── lessons/                         # Lesson, LessonMaterial, валідація файлів
│   ├── migrations/                  # Міграції уроків і матеріалів
│   │   ├── __init__.py              # Пакет міграцій lessons
│   │   └── 0001_initial.py          # Початкова схема Lesson та LessonMaterial
│   ├── __init__.py                  # Ініціалізація пакета lessons
│   ├── admin.py                     # Адміністрування уроків і матеріалів
│   ├── apps.py                      # Конфігурація застосунку lessons
│   ├── exceptions.py                # Доменні винятки уроків і матеріалів
│   ├── models.py                    # Моделі Lesson та LessonMaterial
│   ├── repositories.py              # Запити до БД для уроків і матеріалів
│   ├── serializers.py               # Серіалізатори уроків і завантаження файлів
│   ├── services.py                  # Бізнес-логіка уроків, матеріалів та генерації опису
│   ├── tests.py                     # Тести уроків, матеріалів і валідації файлів
│   ├── validators.py                # Валідація типу та розміру завантажених файлів
│   └── views.py                     # LessonViewSet та LessonMaterialViewSet
│
├── enrollments/                     # Enrollment, підтвердження запису
│   ├── migrations/                  # Міграції записів на курси
│   │   ├── __init__.py              # Пакет міграцій enrollments
│   │   └── 0001_initial.py          # Початкова схема Enrollment
│   ├── __init__.py                  # Ініціалізація пакета enrollments
│   ├── admin.py                     # Адміністрування записів на курси
│   ├── apps.py                      # Конфігурація застосунку enrollments
│   ├── confirmation.py              # Логіка підтвердження/обробки запису на курс
│   ├── exceptions.py                # Доменні винятки записів на курси
│   ├── models.py                    # Модель Enrollment та обмеження унікальності
│   ├── repositories.py              # Запити до БД для записів на курси
│   ├── serializers.py               # Серіалізатори створення, оновлення та перегляду записів
│   ├── services.py                  # Бізнес-правила запису студентів на курси
│   ├── tests.py                     # Тести записів на курси та вкладеного endpoint-у
│   └── views.py                     # EnrollmentViewSet та запис на курс за course_id
│
├── learning_progress/               # LessonProgress
│   ├── migrations/                  # Міграції прогресу навчання
│   │   ├── __init__.py              # Пакет міграцій learning_progress
│   │   └── 0001_initial.py          # Початкова схема LessonProgress
│   ├── __init__.py                  # Ініціалізація пакета learning_progress
│   ├── admin.py                     # Адміністрування прогресу проходження уроків
│   ├── apps.py                      # Конфігурація застосунку learning_progress
│   ├── models.py                    # Модель LessonProgress та обмеження унікальності
│   ├── repositories.py              # Запити до БД для прогресу студентів
│   ├── services.py                  # Бізнес-логіка відстеження прогресу
│   ├── tests.py                     # Тести прогресу проходження уроків
│   └── views.py                     # Endpoints для роботи з прогресом
│
├── quizzes/                         # Quiz, Question, QuizAttempt
│   ├── migrations/                  # Міграції тестувань
│   │   ├── __init__.py              # Пакет міграцій quizzes
│   │   └── 0001_initial.py          # Початкова схема Quiz, Question, QuizAttempt
│   ├── __init__.py                  # Ініціалізація пакета quizzes
│   ├── admin.py                     # Адміністрування тестів, питань та спроб
│   ├── apps.py                      # Конфігурація застосунку quizzes
│   ├── exceptions.py                # Доменні винятки тестувань
│   ├── models.py                    # Моделі Quiz, Question та QuizAttempt
│   ├── repositories.py              # Запити до БД для тестів і спроб проходження
│   ├── services.py                  # Бізнес-логіка створення та проходження тестів
│   ├── tests.py                     # Тести тестувань і підрахунку результатів
│   └── views.py                     # Endpoints для тестів, питань і спроб
│
├── docs/                            # Документація (ER-діаграма, чекліст)
│   ├── er_diagram.md                # ER-діаграма у форматі Mermaid
│   ├── er-diagrama.svg              # Експортована ER-діаграма у форматі SVG
│   └── stage-checklist.md           # Чекліст відповідності вимогам етапів
│
├── evidence/                        # Артефакти запуску тестів
│   └── pytest-results.txt           # Збережений вивід прогону pytest
│
├── cache/                           # Локальний кеш
├── htmlcov/                         # Звіт покриття тестами (pytest-cov)
├── media/                           # Завантажені медіафайли
│
├── .coverage                        # Локальні дані покриття коду тестами
├── .env                             # Локальні змінні оточення (НЕ в Git)
├── .env.example                     # Шаблон змінних оточення
├── .gitattributes                   # Налаштування атрибутів Git
├── .gitignore                       # Виключення файлів і директорій із Git
├── body.json                        # Тестові дані запитів/відповідей (body)
├── conftest.py                      # Спільні фікстури pytest
├── db.sqlite3                       # Локальна база даних SQLite
├── lesson.json                      # Тестовий JSON-файл для запитів уроків
├── login.json                       # Тестовий JSON-файл для входу
├── login_wrong.json                 # Тестовий JSON-файл для некоректного входу
├── logout.json                      # Тестовий JSON-файл для виходу
├── manage.py                        # Утиліта керування Django-проєктом
├── pyproject.toml                   # Конфігурація форматування та лінтерів (Black, Ruff)
├── pytest.ini                       # Конфігурація запуску тестів pytest
├── README.md                        # Загальний опис та інструкція запуску проєкту
├── refresh.json                     # Тестовий JSON-файл для оновлення токена
├── register.json                    # Тестовий JSON-файл для реєстрації
├── register_hacker.json             # Тестовий JSON-файл для перевірки спроб підвищення прав
├── requirements-dev.txt             # Залежності для розробки, форматування та тестування
├── requirements.txt                 # Основні залежності застосунку
└── schema.yaml                      # Специфікація OpenAPI 3.0.3
```
---

## Етапи розробки

### Етап 1. Ініціалізація проєкту та проєктування моделі даних — 12 балів

- [x] Створено Git-репозиторій, налаштовано структуру проєкту, `.gitignore`, `.gitattributes`, `pyproject.toml` (Ruff + Black) та `README.md`.
- [x] Підготовлено каркас проєкту; забезпечено локальний запуск і роботу endpoint-у перевірки стану `GET /health/` (`200` / `503`).
- [x] Спроєктовано доменну модель (10 сутностей у `*/models.py`) та побудовано ER-діаграму (`docs/er_diagram.md`, `docs/er-diagrama.svg`).
- [x] Підключено MySQL 8, оголошено моделі даних, створено та застосовано міграції (`0001_initial.py`).
- [x] Реалізовано репозиторний і сервісний шари (`repositories.py`, `services.py`) із поділом відповідальностей.

### Етап 2. Операції CRUD, зв'язки між сутностями та обробка помилок — 13 балів

- [x] Реалізовано повний CRUD для ключових ресурсів (`Course`, `Lesson`, `Enrollment`, а також модулі матеріалів, прогресу й тестів).
- [x] Налаштовано зв'язки `1:N` (`Course → Lesson`, `Course → Enrollment`, `Lesson → LessonMaterial`) та повернення вкладених даних (`CourseDetailSerializer`, вкладений `POST /api/enrollments/course/{course_id}/`).
- [x] Виявлено та усунено проблему `N+1` за допомогою `select_related`, `prefetch_related` і агрегацій у репозиторіях; додано тести на кількість запитів.
- [x] Реалізовано пагінацію (`StandardPagination`, `max_page_size=100`), фільтрацію (`django-filter`), пошук (`SafeSearchFilter`) та детерміноване сортування (`DeterministicOrderingFilter` із резервним ключем `id`).
- [x] Реалізовано валідацію вхідних даних, єдиний формат помилок RFC 7807 (`config/exceptions.py`, `traceId`, приховування stack trace) та відповідні HTTP-коди (`400`, `401`, `403`, `404`, `409`, `422`, `500`).

### Етап 3. Документування, тестування та робота з файлами — 14 балів

- [x] Згенеровано специфікацію OpenAPI 3.0.3 (`schema.yaml` через `drf-spectacular`) та підключено інтерактивний перегляд Swagger UI (`/api/docs/`).
- [x] Основні endpoints супроводжуються описами через `@extend_schema_view` / `@extend_schema`.
- [x] Розроблено інтеграційні тести (`pytest` + `conftest.py`, фікстури `api`, `make_course`, `teacher`, `student`, `admin_api`) із використанням окремої тестової БД (`test_<DB_NAME>`) та тимчасових медіафайлів.
- [x] Реалізовано завантаження, валідацію типу й розміру (`lessons/validators.py` — `.pdf`, `.mp4`, `.webm`, ліміт `FILE_UPLOAD_MAX_SIZE_MB`) та віддачу URL файлів через `LessonMaterialViewSet`.

### Етап 4. Фонове опрацювання задач, зовнішні інтеграції та оптимізація — 15 балів

- [x] Винесено конфігурацію (`dev`/`prod`) і секрети у змінні оточення (`.env.example`, `config/settings.py`).
- [x] Реалізовано фонове опрацювання без зовнішнього брокера (`config/background_jobs.py`, `config/background_worker.py`, команда `runworker`, `POST /api/lessons/{id}/generate-description/`, `GET /jobs/{job_id}/`).
- [x] Реалізовано виклики зовнішніх REST-сервісів із тайм-аутом, обробкою помилок і кешуванням (`config/geocoding.py`, `config/llm_service.py` + тести).
- [x] Підготовлено тестові дані (`seed_performance_data`), додано індекс (`0003_course_course_status_created_idx.py`) та оформлено блок перевірки запиту через `EXPLAIN ANALYZE`.

### Етап 5. Автентифікація на основі веб-токенів (JWT) — 17 балів

- [x] Реалізовано endpoints реєстрації та входу (`POST /auth/register/`, `POST /auth/login/`) із хешуванням паролів (`users/password_hasher.py`).
- [x] Підключено видачу та перевірку JWT (`djangorestframework-simplejwt`, `Authorization: Bearer <access>`, `GET /auth/me/`).
- [x] Реалізовано роботу з парою токенів `access` / `refresh`, оновлення (`POST /auth/refresh/`) та вихід/відкликання токена (`POST /auth/logout/`).

### Етап 6. Авторизація та захист від типових атак — 17 балів

- [x] Реалізовано RBAC (`admin`, `teacher`, `student` у `users/permissions.py`: `IsAdmin`, `IsTeacherOrAdmin`, `IsOwnerTeacherOrAdmin`, `IsStudent`), перевірку належності ресурсів та endpoints керування ролями (`/users/<user_id>/roles/teacher/`).
- [x] Додано тести безпеки (`courses/test_injection.py`, `courses/test_xss.py`, `config/xss_demo.py`) та зафіксовано підхід до захисту від типових вразливостей, CORS і заголовків безпеки.

### Етап 7. Зовнішня автентифікація (OAuth), керування секретами та валідація — 12 балів

- [x] Винесено секрети з коду та підготовлено тестові сценарії перевірки реєстрації/запитів (зокрема `register.json`, `register_hacker.json`) і валідації вхідних даних.
- [ ] Доукомплектувати / перевірити OAuth (*authorization code flow*), політику ротації секретів і фінальний чек-лист безпеки перед здачею.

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

Подальший розвиток платформи передбачає такі напрями в межах наступних етапів і семестрів курсу:

- **Реальний час** — інтеграція Django Channels та WebSocket для відображення online-статусу й надсилання сповіщень про нові матеріали та оцінки.
- **Відеохостинг** — інтеграція із зовнішніми сервісами, наприклад Vimeo або S3 + CloudFront.
- **AI-перевірка відкритих відповідей** — використання OpenAI API або Hugging Face (`sentence-transformers`).
- **Мікросервіс прогресу** — окремий сервіс для обліку навчального прогресу та видачі сертифікатів.
- **Брокер повідомлень та черги** — перенесення фонових черг і брокера повідомлень (`RabbitMQ` / `Kafka`).
- **Кешування** — використання `Redis` для прискорення доступу до даних.
- **Моніторинг і спостережуваність** — використання Prometheus, Grafana та OpenTelemetry для відстеження стану системи.
- **Контейнеризація** — створення `docker-compose.yml` для спрощення локального запуску та розгортання проєкту.

---

## Ліцензія

Навчальний проєкт (семестр 7).



## CSRF
API використовує Bearer-токен у `Authorization` (не cookie). Браузер не надсилає його
автоматично → CSRF не застосовний. `SessionAuthentication` вимкнено для pure-JWT режиму.