from django.urls import path

from . import views

app_name = "risks"

urlpatterns = [
    path("", views.risk_list, name="list"),
    path("nouveau/", views.risk_create, name="create"),
    path("<uuid:pk>/", views.risk_detail, name="detail"),
    path("<uuid:pk>/modifier/", views.risk_edit, name="edit"),
    path("<uuid:pk>/accepter/", views.risk_accept, name="accept"),
    path("<uuid:pk>/archiver/", views.risk_archive, name="archive"),
]
