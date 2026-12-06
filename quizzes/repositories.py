from .models import Question, Quiz, QuizAttempt


class QuizRepository:
    @staticmethod
    def get_by_lesson(lesson_id):
        return Quiz.objects.filter(lesson_id=lesson_id)

    @staticmethod
    def get_published_by_lesson(lesson_id):
        return Quiz.objects.filter(lesson_id=lesson_id, is_published=True)

    @staticmethod
    def get_by_id(quiz_id):
        return Quiz.objects.filter(id=quiz_id).first()

    @staticmethod
    def create(data):
        return Quiz.objects.create(**data)


class QuestionRepository:
    @staticmethod
    def get_by_quiz(quiz_id):
        return Question.objects.filter(quiz_id=quiz_id).order_by("order", "id")

    @staticmethod
    def create(data):
        return Question.objects.create(**data)


class QuizAttemptRepository:
    @staticmethod
    def get_by_student(student_id):
        return QuizAttempt.objects.select_related("quiz").filter(student_id=student_id)

    @staticmethod
    def get_by_student_and_quiz(student_id, quiz_id):
        return QuizAttempt.objects.filter(student_id=student_id, quiz_id=quiz_id)

    @staticmethod
    def get_by_id(attempt_id):
        return (
            QuizAttempt.objects.select_related("quiz", "student")
            .filter(id=attempt_id)
            .first()
        )

    @staticmethod
    def create(data):
        return QuizAttempt.objects.create(**data)

    @staticmethod
    def update(attempt, data):
        for field, value in data.items():
            setattr(attempt, field, value)
        attempt.save()
        return attempt
