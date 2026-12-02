from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from cyberup.core.views import health, home, security_txt
from cyberup.organizations import views as org_views

# Tout ce qui concerne un client vit sous /o/<org_slug>/ (ADR 0002).
ORG_PREFIX = "o/<slug:org_slug>/"

urlpatterns = [
    path("", home, name="home"),
    path("sante/", health, name="health"),
    path(".well-known/security.txt", security_txt, name="security_txt"),
    path("compte/", include("allauth.urls")),
    path("clients/nouveau/", org_views.create_organization, name="create_organization"),
    path("invitation/<str:token>/", org_views.accept_invitation, name="accept_invitation"),
    path(ORG_PREFIX, include("cyberup.organizations.urls")),
    path(ORG_PREFIX + "evaluations/", include("cyberup.assessments.urls")),
    path(ORG_PREFIX + "risques/", include("cyberup.risks.urls")),
    path(ORG_PREFIX + "actions/", include("cyberup.actions.urls")),
    path(ORG_PREFIX + "preuves/", include("cyberup.evidence.urls")),
    path(ORG_PREFIX + "politiques/", include("cyberup.policies.urls")),
    path(ORG_PREFIX + "rgpd/", include("cyberup.privacy.urls")),
    path(ORG_PREFIX + "rapports/", include("cyberup.reporting.urls")),
    # Admin Django : réservé au consultant, sur une URL non devinable (voir ADMIN_URL).
    path(settings.ADMIN_URL, admin.site.urls),
]
