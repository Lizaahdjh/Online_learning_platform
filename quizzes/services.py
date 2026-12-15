from django.utils import timezone

from enrollments.models import Enrollment
from enrollments.repositories import EnrollmentRepository

from .exceptions import (
    AttemptsExhaustedError,
    QuizNotFoundError,
    QuizNotPublishedError,
)
from .repositories import (
    QuestionRepository,
    QuizAttemptRepository,
    QuizRepository,
)


class QuizService:
    @staticmethod
    def get_quizzes_by_lesson(lesson_id):
        return QuizRepository.get_by_lesson(lesson_id)

    @staticmethod
    def get_quiz(quiz_id):
        return QuizRepository.get_by_id(quiz_id)

    @staticmethod
    def submit_attempt(student_id, quiz_id, answers: dict):
        quiz = QuizRepository.get_by_id(quiz_id)
        if not quiz:
            raise QuizNotFoundError("Тест не знайдено.")
        if not quiz.is_published:
            raise QuizNotPublishedError("Тест ще не опубліковано.")

        # Перевірка enrollment — студент має бути записаний на курс уроку тесту.
        lesson = quiz.lesson
        enrollment = EnrollmentRepository.get_student_course(
            student_id, lesson.course_id
        )
        if not enrollment or enrollment.status != Enrollment.Status.ACTIVE:
            raise QuizNotPublishedError("Ви не записані на курс цього тесту.")

        if quiz.max_attempts > 0:
            attempts = QuizAttemptRepository.get_by_student_and_quiz(
                student_id, quiz_id
            ).count()
            if attempts >= quiz.max_attempts:
                raise AttemptsExhaustedError("Вичерпано максимальну кількість спроб.")

        questions = list(QuestionRepository.get_by_quiz(quiz_id))
        score = 0
        max_score = 0
        for q in questions:
            max_score += q.points
            if str(answers.get(str(q.id), "")).strip() == q.correct_answer.strip():
                score += q.points

        passed = max_score > 0 and (score / max_score * 100) >= quiz.passing_score

        return QuizAttemptRepository.create(
            {
                "student_id": student_id,
                "quiz_id": quiz_id,
                "answers": answers,
                "score": score,
                "max_score": max_score,
                "passed": passed,
                "completed_at": timezone.now(),
            }
        )
