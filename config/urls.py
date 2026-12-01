from django.conf import settings
from django.contrib import admin
from django.urls import path

from cyberup.core.views import health

urlpatterns = [
    path("sante/", health, name="health"),
    # Admin Django : réservé au consultant, sur une URL non devinable (voir ADMIN_URL).
    path(settings.ADMIN_URL, admin.site.urls),
]
