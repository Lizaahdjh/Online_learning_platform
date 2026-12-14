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


class UserRoleService:
    @staticmethod
    def set_teacher(user_id: int, granted: bool) -> None:
        from config.exceptions import NotFoundException
        from users.models import User

        user = User.objects.filter(pk=user_id).first()
        if user is None:
            raise NotFoundException("The user does not exist.")

        new_role = User.Role.TEACHER if granted else User.Role.STUDENT
        if user.role != new_role:
            user.role = new_role
            user.save(update_fields=["role"])
