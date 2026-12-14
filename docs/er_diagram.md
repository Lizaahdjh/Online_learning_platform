# ER-діаграма Online Learning System

Діаграма побудована за моделями Django (`*/models.py`) і відповідає схемі MySQL після
міграцій `0001_initial`. Позначення: **PK** — первинний ключ, **FK** — зовнішній ключ,
**UK** — унікальне значення. Службові таблиці Django (`auth_group`, `auth_permission`,
`django_session`, `django_admin_log` тощо) та звʼязки `User` з групами/правами не показано.

## Повна діаграма

```mermaid
erDiagram
    USER ||--o{ COURSE : "викладач, role=teacher (PROTECT)"
    CATEGORY ||--o{ COURSE : "category (PROTECT)"
    COURSE ||--o{ LESSON : "lessons (CASCADE)"
    COURSE ||--o{ ENROLLMENT : "enrollments (CASCADE)"
    USER ||--o{ ENROLLMENT : "студент, role=student (CASCADE)"
    LESSON ||--o{ LESSON_MATERIAL : "materials (CASCADE)"
    LESSON ||--o{ LESSON_PROGRESS : "progress_records (CASCADE)"
    USER ||--o{ LESSON_PROGRESS : "студент, role=student (CASCADE)"
    LESSON ||--o{ QUIZ : "quizzes (CASCADE)"
    QUIZ ||--o{ QUESTION : "questions (CASCADE)"
    QUIZ ||--o{ QUIZ_ATTEMPT : "attempts (CASCADE)"
    USER ||--o{ QUIZ_ATTEMPT : "студент, role=student (CASCADE)"

    USER {
        bigint id PK
        varchar_150 username UK
        varchar_128 password "хеш пароля"
        varchar_254 email
        varchar_150 first_name
        varchar_150 last_name
        varchar_10 role "admin | teacher | student (ролі в одній таблиці)"
        varchar_20 phone
        varchar_100 avatar "шлях до файлу, nullable"
        boolean is_active
        boolean is_staff
        boolean is_superuser
        datetime last_login "nullable"
        datetime date_joined
        datetime created_at
        datetime updated_at
    }

    CATEGORY {
        bigint id PK
        varchar_100 name UK
        varchar_120 slug UK
        text description
        datetime created_at
    }

    COURSE {
        bigint id PK
        varchar_200 title
        varchar_220 slug UK
        text description
        bigint category_id FK
        bigint teacher_id FK
        varchar_100 image "nullable"
        varchar_20 level "beginner | intermediate | advanced"
        decimal_10_2 price
        int_unsigned duration_hours
        varchar_20 status "draft | published | archived"
        datetime created_at
        datetime updated_at
        varchar_500 location
        float latitude "nullable"
        float longitude "nullable"
    }

    LESSON {
        bigint id PK
        bigint course_id FK
        varchar_200 title
        text description
        varchar_10 lesson_type "text | video"
        text content
        varchar_200 video_url
        int_unsigned order
        int_unsigned duration_minutes
        boolean is_published
        datetime created_at
        datetime updated_at
    }

    LESSON_MATERIAL {
        bigint id PK
        bigint lesson_id FK
        varchar_200 title
        varchar_100 file "шлях до файлу"
        datetime uploaded_at
    }

    ENROLLMENT {
        bigint id PK
        bigint student_id FK "UK разом із course_id"
        bigint course_id FK "UK разом із student_id"
        varchar_15 status "active | completed | cancelled"
        datetime enrolled_at
        datetime completed_at "nullable"
    }

    LESSON_PROGRESS {
        bigint id PK
        bigint student_id FK "UK разом із lesson_id"
        bigint lesson_id FK "UK разом із student_id"
        boolean is_completed
        datetime completed_at "nullable"
    }

    QUIZ {
        bigint id PK
        bigint lesson_id FK
        varchar_200 title
        text description
        smallint_unsigned passing_score "0..100, %"
        int_unsigned time_limit_minutes "0 = без обмежень"
        int_unsigned max_attempts "0 = без обмежень"
        boolean is_published
        datetime created_at
    }

    QUESTION {
        bigint id PK
        bigint quiz_id FK
        text text
        json options "варіанти відповідей"
        varchar_500 correct_answer
        int_unsigned points
        int_unsigned order
    }

    QUIZ_ATTEMPT {
        bigint id PK
        bigint student_id FK
        bigint quiz_id FK
        json answers
        int_unsigned score
        int_unsigned max_score
        boolean passed
        datetime started_at
        datetime completed_at "nullable"
    }
```

## Ролі користувачів

Ролі **не є окремими таблицями**: `Адміністратор`, `Викладач` і `Студент` — це значення поля
`users_user.role`. Одна таблиця замість трьох дозволяє змінювати роль без перенесення даних,
а звʼязки з іншими сутностями йдуть через зовнішні ключі на `User`.

| Роль (`role`) | Звʼязки в схемі | Що дозволено (перевіряється в коді, не в БД) |
|---|---|---|
| `admin` | — | керування всіма курсами, уроками, записами та користувачами |
| `teacher` | `COURSE.teacher_id` -> `USER.id` (1 : N) | створення курсів; зміна й видалення лише власних курсів та їхніх уроків; перегляд записів на свої курси |
| `student` | `ENROLLMENT.student_id`, `LESSON_PROGRESS.student_id`, `QUIZ_ATTEMPT.student_id` | перегляд опублікованих курсів, запис на курс, проходження уроків і тестів |

Належність ресурсу визначається ланцюжком зовнішніх ключів: курс -> `teacher_id`,
урок -> `course_id` -> `teacher_id`, запис -> `course_id` -> `teacher_id`.
Тому для рольового доступу (RBAC) нових таблиць чи міграцій не потрібно.

## Звʼязки та поведінка при видаленні

| Звʼязок | Кардинальність | `on_delete` | Наслідок |
|---|---|---|---|
| User (викладач) → Course (`teacher`) | 1 : N | PROTECT | не можна видалити викладача, що має курси |
| Category → Course | 1 : N | PROTECT | не можна видалити категорію, що має курси |
| Course → Lesson | 1 : N | CASCADE | уроки видаляються разом із курсом |
| Course → Enrollment | 1 : N | CASCADE | API забороняє видаляти курс із записами (409) |
| User (студент) → Enrollment (`student`) | 1 : N | CASCADE | записи видаляються разом зі студентом |
| Lesson → LessonMaterial | 1 : N | CASCADE | матеріали видаляються разом з уроком |
| Lesson → LessonProgress | 1 : N | CASCADE | прогрес видаляється разом з уроком |
| User → LessonProgress | 1 : N | CASCADE | прогрес видаляється разом зі студентом |
| Lesson → Quiz | 1 : N | CASCADE | тести видаляються разом з уроком |
| Quiz → Question | 1 : N | CASCADE | запитання видаляються разом з тестом |
| Quiz → QuizAttempt | 1 : N | CASCADE | спроби видаляються разом з тестом |
| User → QuizAttempt | 1 : N | CASCADE | спроби видаляються разом зі студентом |

## Обмеження унікальності

| Таблиця | Унікальне значення |
|---|---|
| `users_user` | `username` |
| `courses_category` | `name`, `slug` |
| `courses_course` | `slug` |
| `enrollments_enrollment` | `(student_id, course_id)` — `unique_student_course` |
| `learning_progress_lessonprogress` | `(student_id, lesson_id)` — `unique_student_lesson_progress` |

## Звʼязок «багато до багатьох»

`User` ↔ `Course` через `Enrollment` (студент записується на багато курсів, курс має багато
студентів), а `User` ↔ `Lesson` через `LessonProgress`. Обидві звʼязувальні таблиці мають
власні атрибути (статус, дати), тому реалізовані окремими сутностями.

## Як отримати зображення для звіту

- **VS Code:** розширення *Markdown Preview Mermaid Support* — відкрийте попередній перегляд
  (`Ctrl+Shift+V`).
- **Онлайн:** вставте код блоку `mermaid` на <https://mermaid.live> і натисніть
  **Actions → PNG / SVG** (для друку краще SVG або PNG з великим масштабом).
- **GitHub / GitLab** відображають блок автоматично.
