from django.urls import path

from . import views

app_name = "csrf_demo"

urlpatterns = [
    path("", views.form_view, name="form"),
    path("unsafe/register/", views.unsafe_register, name="unsafe-register"),
    path("safe/register/", views.safe_register, name="safe-register"),
    path("attacker/", views.attacker_view, name="attacker"),
    path("reset/", views.reset_view, name="reset"),
]
