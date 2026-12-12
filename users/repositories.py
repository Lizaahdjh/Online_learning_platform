from .models import User


class UserRepository:
    @staticmethod
    def get_all():
        return User.objects.all()

    @staticmethod
    def get_by_id(user_id):
        return User.objects.filter(id=user_id).first()

    @staticmethod
    def get_by_username(username):
        return User.objects.filter(username=username).first()

    @staticmethod
    def get_by_email(email: str):
        return User.objects.filter(email__iexact=email).first()

    @staticmethod
    def get_by_role(role):
        return User.objects.filter(role=role)

    @staticmethod
    def create(data):
        return User.objects.create_user(**data)
