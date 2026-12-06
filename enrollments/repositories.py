from .models import Enrollment


class EnrollmentRepository:
    @staticmethod
    def list_queryset():
        return Enrollment.objects.select_related("student", "course")

    @staticmethod
    def get_by_student(student_id):
        return Enrollment.objects.select_related("course", "student").filter(
            student_id=student_id
        )

    @staticmethod
    def get_by_course(course_id):
        return Enrollment.objects.select_related("course", "student").filter(
            course_id=course_id
        )

    @staticmethod
    def get_by_id(enrollment_id):
        return (
            Enrollment.objects.select_related("course", "student")
            .filter(id=enrollment_id)
            .first()
        )

    @staticmethod
    def get_student_course(student_id, course_id):
        return Enrollment.objects.filter(
            student_id=student_id, course_id=course_id
        ).first()

    @staticmethod
    def create(data):
        return Enrollment.objects.create(**data)

    @staticmethod
    def update(enrollment, data):
        for field, value in data.items():
            setattr(enrollment, field, value)
        enrollment.save()
        return enrollment

    @staticmethod
    def delete(enrollment):
        enrollment.delete()
