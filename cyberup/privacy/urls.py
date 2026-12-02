from django.urls import path

from . import views

app_name = "privacy"

urlpatterns = [
    path("", views.processing_list, name="list"),
    path("nouveau/", views.processing_create, name="create"),
    path("export.csv", views.processing_export, name="export"),
    path("<uuid:pk>/", views.processing_detail, name="detail"),
    path("<uuid:pk>/modifier/", views.processing_edit, name="edit"),
    path("<uuid:pk>/archiver/", views.processing_archive, name="archive"),
]
