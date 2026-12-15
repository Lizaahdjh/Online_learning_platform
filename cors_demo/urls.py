from django.urls import path

from . import views

app_name = "cors_demo"

urlpatterns = [
    path("", views.cors_page, name="page"),
    path("stub/", views.cors_page_stub, name="stub"),
]
