"""Middlewares de sécurité des comptes."""

import time
from collections.abc import Callable

from allauth.mfa.utils import is_mfa_enabled
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _

# Chemins accessibles sans MFA configurée (sinon l'utilisateur ne pourrait pas l'activer).
MFA_EXEMPT_PREFIXES = ("/compte/", "/static/", "/sante/")


class EnforceMFAMiddleware:
    """MFA obligatoire pour tous les rôles (ADR 0003).

    Un utilisateur connecté sans facteur MFA est renvoyé vers l'activation du TOTP.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        user = request.user
        if (
            user.is_authenticated
            and not request.path.startswith(MFA_EXEMPT_PREFIXES)
            and not is_mfa_enabled(user)
        ):
            messages.info(
                request,
                _("La double authentification est obligatoire. Configurez-la pour continuer."),
            )
            return redirect(reverse("mfa_activate_totp"))
        return self.get_response(request)


class IdleTimeoutMiddleware:
    """Déconnecte après SESSION_IDLE_TIMEOUT secondes d'inactivité."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            now = int(time.time())
            last = request.session.get("last_activity")
            if last is not None and now - last > settings.SESSION_IDLE_TIMEOUT:
                logout(request)
                messages.info(request, _("Session expirée après inactivité."))
                return redirect_to_login(request.get_full_path())
            request.session["last_activity"] = now
        return self.get_response(request)
