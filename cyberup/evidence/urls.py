from django.urls import path

from . import views

app_name = "evidence"

urlpatterns = [
    path("", views.evidence_list, name="list"),
    path("deposer/", views.evidence_upload, name="upload"),
    path("<uuid:pk>/telecharger/", views.evidence_download, name="download"),
    path("<uuid:pk>/archiver/", views.evidence_archive, name="archive"),
]
