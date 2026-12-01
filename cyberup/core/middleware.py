from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from .tenancy import clear_db_context, set_db_context_for_user


class TenantContextMiddleware:
    """Pose le contexte RLS au début de chaque requête et l'efface à la fin."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        set_db_context_for_user(request.user)
        try:
            return self.get_response(request)
        finally:
            clear_db_context()
