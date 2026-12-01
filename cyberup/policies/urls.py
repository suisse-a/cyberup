from django.urls import path

from . import views

app_name = "policies"

urlpatterns = [
    path("", views.policy_list, name="list"),
    path("nouvelle/", views.policy_create, name="create"),
    path("<uuid:pk>/", views.policy_detail, name="detail"),
    path("<uuid:pk>/brouillon/", views.version_edit, name="edit"),
    path("<uuid:pk>/nouvelle-version/", views.version_new, name="new_version"),
    path("<uuid:pk>/approuver/", views.version_approve, name="approve"),
    path("<uuid:pk>/publier/", views.version_publish, name="publish"),
    path("<uuid:pk>/prendre-connaissance/", views.acknowledge, name="acknowledge"),
]
