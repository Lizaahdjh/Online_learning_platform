from users.password_hasher import hash_password, verify_password
from users.repositories import UserRepository


class InvalidCredentialsError(Exception):
    """Невірні облікові дані (email або пароль)."""

    default_detail = "Invalid email or password."


class AuthService:
    @staticmethod
    def register(data: dict):
        """
        Створює користувача з роллю student (Attendee).
        Хешує пароль через bcrypt. Повертає User.
        """
        email = data["email"].strip().lower()
        if UserRepository.get_by_email(email):
            raise ValueError("An account with this email already exists.")

        password_hash = hash_password(data["password"])

        # username = email (щоб було унікальне)
        user = UserRepository.create(
            {
                "username": email,
                "email": email,
                "first_name": data["first_name"].strip(),
                "last_name": data["last_name"].strip(),
                "password": password_hash,  # встановлюється через set_password
                "role": "student",  # Attendee
            }
        )
        # Оскільки create_user хешує пароль, а ми передали bcrypt-хеш,
        # встановлюємо його напряму:
        user.password = password_hash
        user.save(update_fields=["password"])
        return user

    @staticmethod
    def login(email: str, password: str):
        """
        Перевіряє email+password. Повертає User або InvalidCredentialsError.
        """
        user = UserRepository.get_by_email(email.strip().lower())
        if user is None or not verify_password(password, user.password):
            raise InvalidCredentialsError()
        return user
