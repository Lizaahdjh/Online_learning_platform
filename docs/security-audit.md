# Аудит безпеки 

## 1. Де зберігаються секрети?

| Секрет | Де зберігається | У Git? |
|---|---|---|
| `DJANGO_SECRET_KEY` | `.env` / env | ❌ Ні |
| `JWT_SECRET` | `.env` / env | ❌ Ні |
| `DB_PASSWORD` | `.env` / env | ❌ Ні |
| `LLM_API_KEY` | `.env` / env | ❌ Ні |
| `GOOGLE_OAUTH2_KEY` | `.env` / env | ❌ Ні |
| `GOOGLE_OAUTH2_SECRET` | `.env` / env | ❌ Ні |

**Перевірка:**

```bash
git grep -I -l -i -E 'password|secret|api.?key|token'
```

**Результат:** `.env.example` (лише приклади), `requirements.txt` (назви пакетів), `docs/` (документація).

Робочих секретів у Git немає.

## 2. Що станеться без ключа?

У `config/settings.py` передбачена перевірка наявності секретного ключа:

```python
if not SECRET_KEY or not str(SECRET_KEY).strip():
    raise ValueError("DJANGO_SECRET_KEY is required.")
```

**Результат:** API відмовляється запускатися, якщо секретний ключ відсутній або порожній. Стандартне значення замість нього не підставляється.

## 3. Чи є секрети в журналах?

- `config/geocoding.py`: `logger.info("Geocoding: %s", address)` — записується лише адреса, без `GEOCODING_USER_AGENT` і повного URL.
- `config/llm_service.py`: `logger.info("LLM call: model=%s, prompt_len=%d", ...)` — інформація про модель і довжину запиту, без `LLM_API_KEY`.
- `users/views.py`: `logger` не записує токени та паролі.
- `config/exceptions.py`: `logger.error("Unhandled exception (traceId=%s)", ...)` — клієнту не повертається stack trace, але traceback записується в журнали (лише для debug).

**Перевірка:** пошук за шаблоном `logger.*%s.*key|secret|token` не виявив збігів.

## 4. Чи захищені важливі операції?

| Операція | Без токена | Без дозволу |
|---|---|---|
| `GET /auth/me/` | **401** | — |
| `PATCH /api/courses/{id}/` | **401** | **403** (чужий курс) |
| `POST /api/courses/` | **401** | **403** (student) |
| `POST /auth/logout/` | **401** | — |
| `GET /api/enrollments/` | **401** | **403** (чужий запис) |

**Перевірка:** `config/test_csrf.py`, `courses/tests.py`, `users/tests.py`.

## 5. Чи перевірені залежності?

Для перевірки залежностей використовується `pip-audit`.

Встановлення та запуск:

```bash
pip install pip-audit
pip-audit
```

**Результат перевірки:**  
`[Записати результат: 0 vulnerabilities або перелік виявлених вразливостей]`.

## 6. Ротація секретів

- **`JWT_SECRET`** — змінити значення в `.env` і перезапустити API. Старі access-токени стають недійсними; refresh-токени в БД потрібно окремо відкликати (logout).
- **`GOOGLE_OAUTH2_SECRET`** — створити новий секрет у Google Cloud Console та оновити `.env`.
- **`LLM_API_KEY`** — створити новий ключ у Gemini/OpenAI та оновити `.env`.
- **`DB_PASSWORD`** — змінити пароль користувача MySQL за допомогою `ALTER USER`, після чого оновити `.env`.

**У разі витоку:** старий ключ потрібно негайно відкликати, не очікуючи завершення безперервної роботи системи.

## 7. OWASP Top 10:2025 — напрями перевірки

| Ризик | Реалізований або запланований захист |
|---|---|
| A01 Broken Access Control | RBAC та перевірка власності ресурсів (`users/permissions.py`) |
| A02 Cryptographic Failures | HTTPS, HSTS, bcrypt |
| A03 Injection | Django ORM (`test_injection.py`) |
| A04 Insecure Design | Бізнес-правила в сервісному шарі |
| A05 Security Misconfiguration | `check --deploy` — 0 issues |
| A06 Vulnerable Components | Перевірка залежностей через `pip-audit` |
| A07 Authentication Failures | JWT, bcrypt, OAuth |
| A08 Software and Data Integrity Failures | Перевірка налаштування `integrity` у `pyproject.toml` |
| A09 Security Logging and Monitoring Failures | Журнали без секретів |
| A10 Server-Side Request Forgery (SSRF) | Зовнішні API з налаштованими тайм-аутами |