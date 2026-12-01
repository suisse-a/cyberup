from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from cyberup.core.views import health, home

urlpatterns = [
    path("", home, name="home"),
    path("sante/", health, name="health"),
    path("compte/", include("allauth.urls")),
    # Admin Django : réservé au consultant, sur une URL non devinable (voir ADMIN_URL).
    path(settings.ADMIN_URL, admin.site.urls),
]
