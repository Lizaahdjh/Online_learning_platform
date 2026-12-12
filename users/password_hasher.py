import bcrypt

BCRYPT_ROUNDS = 12


def hash_password(password: str) -> str:
    """Повертає bcrypt-хеш (рядок із salt і cost)."""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Перевіряє пароль за bcrypt-хешем."""
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False
