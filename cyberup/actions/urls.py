from django.urls import path

from . import views

app_name = "actions"

urlpatterns = [
    path("", views.action_list, name="list"),
    path("nouvelle/", views.action_create, name="create"),
    path("<uuid:pk>/modifier/", views.action_edit, name="edit"),
    path("<uuid:pk>/statut/", views.action_status, name="status"),
]
