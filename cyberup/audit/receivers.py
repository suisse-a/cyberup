"""Branche les événements d'authentification sur le journal d'audit."""

from typing import Any

from allauth.account.signals import password_changed, password_reset
from allauth.mfa.signals import authenticator_added, authenticator_removed, authenticator_reset
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .services import log


@receiver(user_logged_in)
def _logged_in(sender: Any, request: Any, user: Any, **kwargs: Any) -> None:
    log("auth.connexion", request=request, actor=user)


@receiver(user_logged_out)
def _logged_out(sender: Any, request: Any, user: Any, **kwargs: Any) -> None:
    if user is not None:
        log("auth.deconnexion", request=request, actor=user)


@receiver(user_login_failed)
def _login_failed(sender: Any, credentials: dict[str, Any], request: Any = None, **kw: Any) -> None:
    # Seul l'identifiant saisi est conservé, jamais le mot de passe.
    log(
        "auth.echec_connexion", request=request, identifiant=str(credentials.get("email", ""))[:254]
    )


@receiver(password_changed)
def _password_changed(sender: Any, request: Any, user: Any, **kwargs: Any) -> None:
    log("auth.mot_de_passe_modifie", request=request, actor=user)


@receiver(password_reset)
def _password_reset(sender: Any, request: Any, user: Any, **kwargs: Any) -> None:
    log("auth.mot_de_passe_reinitialise", request=request, actor=user)


@receiver(authenticator_added)
def _mfa_added(sender: Any, request: Any, user: Any, authenticator: Any, **kw: Any) -> None:
    log("mfa.ajout", request=request, actor=user, type=authenticator.type)


@receiver(authenticator_removed)
def _mfa_removed(sender: Any, request: Any, user: Any, authenticator: Any, **kw: Any) -> None:
    log("mfa.suppression", request=request, actor=user, type=authenticator.type)


@receiver(authenticator_reset)
def _mfa_reset(sender: Any, request: Any, user: Any, authenticator: Any, **kw: Any) -> None:
    log("mfa.reinitialisation", request=request, actor=user, type=authenticator.type)
