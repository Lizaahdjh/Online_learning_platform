"""Pipeline для social-auth: створення/оновлення Google-користувача."""

from django.contrib.auth import get_user_model

User = get_user_model()


def create_google_user(backend, details, response, uid, user=None, *args, **kwargs):
    """Створює або повертає користувача за Google ID.

    - Якщо google_id уже є — повертає існуючого (ролі зберігаються).
    - Якщо email уже є локально — повертає None (конфлікт → 409).
    - Інакше — створює нового з роллю student.
    """
    if user:
        return {"user": user}  # уже асоційований

    google_id = uid
    email = (details.get("email") or "").strip().lower()
    first_name = (details.get("first_name") or "")[:150]
    last_name = (details.get("last_name") or "")[:150]

    # 1. Шукаємо за google_id
    existing = User.objects.filter(google_id=google_id).first()
    if existing:
        return {"user": existing}

    # 2. Конфлікт email — не об'єднуємо автоматично
    if email and User.objects.filter(email__iexact=email).exists():
        # social-auth обробить None як помилку → 400/409
        return {"user": None}

    # 3. Новий користувач
    user = User.objects.create_user(
        username=email or f"google_{google_id}",
        email=email,
        first_name=first_name,
        last_name=last_name,
        role="student",  # аналог Attendee
        google_id=google_id,
        password=None,  # необов'язковий; вхід лише через Google
    )
    return {"user": user}
