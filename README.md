# Online Learning System

Інформаційна система для організації онлайн-навчання: створення курсів і уроків, розміщення навчальних матеріалів, відстеження прогресу здобувачів та проведення тестувань.

**Технологічний стек:** Python 3.13.5, Django 5.2.19, Django REST Framework 3.18, MySQL 8.0.46, `mysqlclient` 2.3.2.  
**Інструменти якості коду:** Ruff, Black, pytest.

---

## Зміст

1. [Архітектура](#архітектура)
2. [Швидкий старт](#швидкий-старт)
3. [Ендпоінти API](#ендпоінти-api)
4. [Аутентифікація та RBAC](#аутентифікація-та-rbac)
5. [Обробка помилок (RFC 7807)](#обробка-помилок-rfc-7807)
6. [Перевірка N+1](#перевірка-n1)
7. [Тестування та якість коду](#тестування-та-якість-коду)
8. [Структура проєкту](#структура-проєкту)
9. [Етапи розробки](#етапи-розробки)
10. [Доменна модель та ER-діаграма](#доменна-модель-та-er-діаграма)
11. [Плани на майбутнє](#плани-на-майбутнє)
12. [Ліцензія](#ліцензія)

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
git clone <repo-url>
cd online_learning_django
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
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Після запуску сервер буде доступний за адресою `http://127.0.0.1:8000/`.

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

### HTTP-статуси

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
├── config/                          # Налаштування, URL, health check, RFC 7807
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── settings.py                  # MySQL, DRF, LOGGING
│   ├── urls.py                      # Маршрутизація та Swagger
│   ├── views.py                     # health_check
│   ├── exceptions.py                # RFC 7807 та доменні винятки
│   ├── filters.py                   # Фільтри пошуку та сортування
│   └── pagination.py                # StandardPagination (max_page_size=100)
│
├── users/                           # Користувачі та ролі
│   ├── models.py                    # User (admin/teacher/student)
│   ├── admin.py
│   ├── permissions.py               # RBAC permissions
│   ├── repositories.py
│   ├── tests.py
│   ├── views.py
│   └── migrations/
│       └── 0001_initial.py
│
├── courses/                         # Курси та категорії
│   ├── models.py
│   ├── serializers.py               # List/Detail/Write serializers
│   ├── views.py                     # CourseViewSet та RBAC
│   ├── repositories.py              # select_related, annotate
│   ├── services.py                  # Бізнес-логіка та винятки
│   ├── exceptions.py
│   ├── filters.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── lessons/                         # Уроки та матеріали
│   ├── models.py
│   ├── serializers.py
│   ├── views.py                     # LessonViewSet та RBAC
│   ├── repositories.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── enrollments/                     # Записи студентів на курси
│   ├── models.py                    # UniqueConstraint (student, course)
│   ├── serializers.py
│   ├── views.py                     # EnrollmentViewSet
│   ├── repositories.py
│   ├── services.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── learning_progress/               # Прогрес навчання
│   ├── models.py                    # LessonProgress
│   ├── views.py
│   ├── repositories.py
│   ├── services.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── quizzes/                         # Тести та спроби проходження
│   ├── models.py                    # Quiz, Question, QuizAttempt
│   ├── views.py
│   ├── repositories.py
│   ├── services.py
│   ├── admin.py
│   ├── tests.py
│   └── migrations/
│       └── 0001_initial.py
│
├── docs/                            # Документація
│   ├── er_diagram.md                # ER-діаграма (Mermaid)
│   └── stage-1-2-checklist.md       # Відповідність вимогам
│
├── .env                             # Локальні змінні (не додавати до Git)
├── .env.example                     # Шаблон змінних середовища
├── .gitignore
├── manage.py
├── pyproject.toml                   # Налаштування Ruff та Black
├── pytest.ini                       # Налаштування pytest та pytest-django
├── requirements.txt                 # Основні залежності
├── requirements-dev.txt             # Основні та dev-залежності
└── README.md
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

### Наступні етапи

- [ ] Етапи 3–4: JWT-автентифікація та повноцінне керування доступом.
- [ ] Етап 5: JWT із парою токенів access + refresh.
- [ ] Етап 6+: WebSocket / Django Channels, інтеграція з відеохостингом, AI-перевірка відповідей, мікросервіс прогресу.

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

---

## Плани на майбутнє

Подальший розвиток системи передбачає:

- JWT-аутентифікацію за допомогою `djangorestframework-simplejwt`;
- функції реального часу на Django Channels / WebSocket: онлайн-статус і сповіщення про нові матеріали та оцінки;
- інтеграцію з відеохостингом, наприклад Vimeo або S3 + CloudFront;
- AI-перевірку відкритих відповідей за допомогою OpenAI API або Hugging Face (`sentence-transformers`);
- окремий мікросервіс обліку прогресу та видачі сертифікатів;
- моніторинг за допомогою Prometheus і Grafana;
- Docker Compose для локального запуску.

---

## Ліцензія

Навчальний проєкт (семестр 7).