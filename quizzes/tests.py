import pytest

from enrollments.models import Enrollment
from lessons.models import Lesson

from .exceptions import (
    AttemptsExhaustedError,
    QuizNotFoundError,
    QuizNotPublishedError,
)
from .models import Question, Quiz
from .services import QuizService

pytestmark = pytest.mark.django_db


@pytest.fixture
def quiz(make_course, student):
    course = make_course(status="published")
    lesson = Lesson.objects.create(course=course, title="L")
    Enrollment.objects.create(student=student, course=course, status="active")
    quiz = Quiz.objects.create(
        lesson=lesson, title="Q", passing_score=50, is_published=True
    )
    Question.objects.create(quiz=quiz, text="1+1", correct_answer="2", points=2)
    Question.objects.create(quiz=quiz, text="2+2", correct_answer="4", points=2)
    return quiz


class TestSubmitAttempt:
    def test_scoring_and_pass(self, quiz, student):
        questions = list(quiz.questions.all())
        answers = {str(questions[0].id): "2", str(questions[1].id): "wrong"}
        attempt = QuizService.submit_attempt(student.id, quiz.id, answers)
        assert (attempt.score, attempt.max_score) == (2, 4)
        assert attempt.passed is True  # 50% >= passing_score 50

    def test_unknown_quiz(self, student):
        with pytest.raises(QuizNotFoundError) as error:
            QuizService.submit_attempt(student.id, 99999, {})
        assert error.value.status_code == 404

    def test_unpublished_quiz(self, quiz, student):
        quiz.is_published = False
        quiz.save()
        with pytest.raises(QuizNotPublishedError) as error:
            QuizService.submit_attempt(student.id, quiz.id, {})
        assert error.value.status_code == 422

    def test_attempts_limit(self, quiz, student):
        quiz.max_attempts = 1
        quiz.save()
        QuizService.submit_attempt(student.id, quiz.id, {})
        with pytest.raises(AttemptsExhaustedError):
            QuizService.submit_attempt(student.id, quiz.id, {})
