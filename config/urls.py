import sys

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from config import xss_demo
from config.views import health_check, job_status
from courses.views import CourseCoverViewSet, CourseViewSet
from enrollments.views import EnrollmentViewSet
from learning_progress.views import LessonProgressViewSet
from lessons.views import LessonMaterialViewSet, LessonViewSet
from quizzes.views import QuizViewSet
from users.views import (
    LoginView,
    google_complete,
    google_login,
    logout,
    manage_teacher_role,
    me,
    register,
)

router = DefaultRouter()
router.register(r"courses", CourseViewSet, basename="course")
router.register(r"lessons", LessonViewSet, basename="lesson")
router.register(r"enrollments", EnrollmentViewSet, basename="enrollment")
router.register(r"quizzes", QuizViewSet, basename="quiz")
router.register(r"progress", LessonProgressViewSet, basename="progress")
router.register(
    r"lesson-materials",
    LessonMaterialViewSet,
    basename="lesson-material",
)

course_cover = CourseCoverViewSet.as_view({"post": "create", "get": "retrieve"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("jobs/<str:job_id>/", job_status, name="job-status"),
    path("api/", include(router.urls)),
    path("auth/register/", register, name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", logout, name="auth-logout"),
    path("auth/me/", me, name="auth-me"),
    path(
        "users/<int:user_id>/roles/<str:role>/",
        manage_teacher_role,
        name="user-role-manage",
    ),
    path(
        "api/courses/<int:course_pk>/cover/",
        course_cover,
        name="course-cover",
    ),
    # --- Google OAuth (Етап 7) ---
    path("auth/google/login/", google_login, name="google-login"),
    path(
        "auth/complete/google-oauth2/",
        google_complete,
        name="google-complete",
    ),
    path("auth/", include("social_django.urls", namespace="social")),
]

# --- Демо-маршрути (лише для DEBUG або pytest) ---

if settings.DEBUG or "pytest" in sys.modules:
    urlpatterns += [
        path("csrf-demo/", include("csrf_demo.urls")),
        path("xss-demo/unsafe/<int:course_id>/", xss_demo.unsafe_card),
        path("xss-demo/safe/<int:course_id>/", xss_demo.safe_card),
        path("cors-demo/", include("cors_demo.urls")),
    ]


if settings.DEBUG:
    urlpatterns += [
        path(
            "api/schema/",
            SpectacularAPIView.as_view(),
            name="schema",
        ),
        path(
            "api/docs/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
    ]

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
