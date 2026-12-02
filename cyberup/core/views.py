from typing import TYPE_CHECKING, cast

from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

if TYPE_CHECKING:
    from cyberup.accounts.models import User


@require_GET
def health(request: HttpRequest) -> JsonResponse:
    """Sonde de santé pour la supervision. N'expose aucune information interne."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:  # noqa: BLE001 - toute erreur de base = service indisponible
        return JsonResponse({"status": "indisponible"}, status=503)
    return JsonResponse({"status": "ok"})


@require_GET
def security_txt(request: HttpRequest) -> HttpResponse:
    """RFC 9116 : comment signaler une vulnérabilité."""
    from datetime import timedelta

    from django.conf import settings
    from django.utils import timezone

    expires = (timezone.now() + timedelta(days=180)).replace(microsecond=0)
    lines = [
        f"Contact: {settings.SECURITY_CONTACT}",
        f"Expires: {expires.isoformat().replace('+00:00', 'Z')}",
        "Preferred-Languages: fr, en",
        f"Canonical: {settings.SITE_URL.rstrip('/')}/.well-known/security.txt",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@login_required
def home(request: HttpRequest) -> HttpResponse:
    """Liste des espaces clients. Un client unique (hors consultant) : accès direct."""
    from cyberup.core.permissions import is_platform_consultant
    from cyberup.organizations.models import Membership

    memberships = list(
        Membership.objects.filter(
            user=cast("User", request.user), is_active=True, organization__is_active=True
        )
        .select_related("organization")
        .order_by("organization__name")
    )
    consultant = is_platform_consultant(request.user)
    if len(memberships) == 1 and not consultant:
        return redirect("organizations:home", org_slug=memberships[0].organization.slug)
    return render(
        request, "core/home.html", {"memberships": memberships, "is_consultant": consultant}
    )
