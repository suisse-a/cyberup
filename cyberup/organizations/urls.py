"""URL d'un espace client : toutes sous /o/<org_slug>/ et toutes décorées par org_view."""

from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    path("", views.org_home, name="home"),
    path("parametres/", views.org_settings, name="settings"),
    path("membres/", views.members, name="members"),
    path("membres/inviter/", views.invite, name="invite"),
    path("membres/<uuid:pk>/role/", views.change_role, name="change_role"),
    path("membres/<uuid:pk>/acces/", views.toggle_member, name="toggle_member"),
    path("invitations/<uuid:pk>/revoquer/", views.revoke_invitation, name="revoke_invitation"),
]
