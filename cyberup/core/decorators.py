from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any

from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse

from .permissions import Perm, has_perm

if TYPE_CHECKING:
    from cyberup.organizations.models import Membership, Organization

View = Callable[..., HttpResponse]


class OrgRequest(HttpRequest):
    """Requête d'une vue ``org_view`` : client et appartenance garantis (pour le typage)."""

    organization: Organization
    membership: Membership


def org_view(perm: Perm) -> Callable[[View], View]:
    """Décorateur obligatoire de toute vue sous /o/<org_slug>/.

    - client introuvable ou utilisateur non membre actif : 404 (on ne révèle rien) ;
    - membre sans la permission : 403 ;
    - sinon : ``request.organization`` et ``request.membership`` sont renseignés.
    """

    def decorator(view: View) -> View:
        @wraps(view)
        def wrapper(request: HttpRequest, org_slug: str, *args: Any, **kwargs: Any) -> HttpResponse:
            from cyberup.organizations.models import Membership

            if not request.user.is_authenticated:
                from django.contrib.auth.views import redirect_to_login

                return redirect_to_login(request.get_full_path())
            membership = (
                Membership.objects.select_related("organization")
                .filter(organization__slug=org_slug, user=request.user, is_active=True)
                .first()
            )
            if membership is None or not membership.organization.is_active:
                raise Http404
            if not has_perm(membership, perm):
                raise PermissionDenied
            request.organization = membership.organization  # type: ignore[attr-defined]
            request.membership = membership  # type: ignore[attr-defined]
            return view(request, *args, **kwargs)

        wrapper.org_view_perm = perm  # type: ignore[attr-defined]  # vérifié par les tests
        return wrapper

    return decorator
