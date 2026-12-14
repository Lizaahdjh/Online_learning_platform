from django.contrib.auth.hashers import check_password

from users.repositories import UserRepository


class InvalidCredentialsError(Exception):
    default_detail = "Invalid email or password."


class AuthService:
    @staticmethod
    def register(data: dict):
        email = data["email"].strip().lower()

        if UserRepository.get_by_email(email):
            raise ValueError("An account with this email already exists.")

        return UserRepository.create(
            {
                "username": email,
                "email": email,
                "first_name": data["first_name"].strip(),
                "last_name": data["last_name"].strip(),
                "password": data["password"],
                "role": "student",
            }
        )

    @staticmethod
    def login(email: str, password: str):
        user = UserRepository.get_by_email(email.strip().lower())

        if user is None or not check_password(password, user.password):
            raise InvalidCredentialsError()

        return user
