from django.urls import path

from . import views

app_name = "reporting"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("generer/", views.report_create, name="create"),
    path("<uuid:pk>/telecharger/", views.report_download, name="download"),
]
