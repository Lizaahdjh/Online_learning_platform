from django.utils import timezone

from config.background_jobs import BackgroundJobType, task_queue
from courses.exceptions import CourseNotFoundError
from courses.models import Course
from courses.repositories import CourseRepository
from users.models import User
from users.repositories import UserRepository

from .exceptions import (
    AlreadyEnrolledError,
    CourseNotPublishedError,
    EnrollmentNotFoundError,
    NotAStudentError,
    StudentNotFoundError,
)
from .models import Enrollment
from .repositories import EnrollmentRepository


class EnrollmentService:
    @staticmethod
    def get_queryset():
        return EnrollmentRepository.list_queryset()

    @staticmethod
    def get_student_enrollments(student_id):
        return EnrollmentRepository.get_by_student(student_id)

    # === Приватні перевірки (DRY) ===

    @staticmethod
    def _ensure_course_published(course):
        if course.status != Course.Status.PUBLISHED:
            raise CourseNotPublishedError(
                "Записатися можна лише на опублікований курс."
            )

    @staticmethod
    def _ensure_student(student):
        if student.role != User.Role.STUDENT:
            raise NotAStudentError("Записувати на курс можна лише студентів.")

    @staticmethod
    def _ensure_course_exists(course_id):
        course = CourseRepository.get_by_id(course_id)
        if not course:
            raise CourseNotFoundError(f"Курс з id={course_id} не знайдено.")
        return course

    @staticmethod
    def _ensure_student_exists(student_id):
        student = UserRepository.get_by_id(student_id)
        if not student:
            raise StudentNotFoundError(f"Користувача з id={student_id} не знайдено.")
        return student

    @staticmethod
    def enroll_student(student_id, course_id):
        """Єдине місце бізнес-правил запису (REST і nested endpoint)."""
        course = EnrollmentService._ensure_course_exists(course_id)
        student = EnrollmentService._ensure_student_exists(student_id)
        EnrollmentService._ensure_student(student)
        EnrollmentService._ensure_course_published(course)

        existing = EnrollmentRepository.get_student_course(student_id, course_id)
        if existing:
            if existing.status != Enrollment.Status.CANCELLED:
                raise AlreadyEnrolledError("Студент уже записаний на цей курс.")
            enrollment = EnrollmentRepository.update(
                existing,
                {"status": Enrollment.Status.ACTIVE, "completed_at": None},
            )
        else:
            enrollment = EnrollmentRepository.create(
                {"student_id": student_id, "course_id": course_id}
            )

        email = student.email or student.username
        job_id = task_queue.create_job(
            job_type=BackgroundJobType.SEND_ENROLLMENT_CONFIRMATION,
            payload={"email": email},
        )

        return EnrollmentRepository.get_by_id(enrollment.id), job_id

    @staticmethod
    def change_status(enrollment, new_status):
        data = {"status": new_status}
        if new_status == Enrollment.Status.COMPLETED:
            data["completed_at"] = timezone.now()
        else:
            data["completed_at"] = None
        return EnrollmentRepository.update(enrollment, data)

    @staticmethod
    def complete_enrollment(enrollment_id):
        enrollment = EnrollmentRepository.get_by_id(enrollment_id)
        if not enrollment:
            raise EnrollmentNotFoundError("Запис не знайдено.")
        return EnrollmentService.change_status(enrollment, Enrollment.Status.COMPLETED)

    @staticmethod
    def cancel_enrollment(enrollment_id):
        enrollment = EnrollmentRepository.get_by_id(enrollment_id)
        if not enrollment:
            raise EnrollmentNotFoundError("Запис не знайдено.")
        return EnrollmentService.change_status(enrollment, Enrollment.Status.CANCELLED)

    @staticmethod
    def delete_enrollment(enrollment):
        EnrollmentRepository.delete(enrollment)
