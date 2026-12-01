from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.audit.services import log
from cyberup.core.decorators import org_view
from cyberup.core.permissions import Perm, can_manage_member, has_perm, is_platform_consultant

from . import services
from .forms import AcceptInvitationForm, InviteForm, OrganizationForm, RoleForm
from .models import Invitation, Membership


@login_required
def create_organization(request: HttpRequest) -> HttpResponse:
    if not is_platform_consultant(request.user):
        raise PermissionDenied
    form = OrganizationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        org = services.create_organization(
            creator=request.user, request=request, **form.cleaned_data
        )
        messages.success(request, _("Client créé."))
        return redirect("organizations:home", org_slug=org.slug)
    return render(request, "organizations/organization_form.html", {"form": form})


@org_view(Perm.READ_POLICIES)
def org_home(request: HttpRequest) -> HttpResponse:
    if not has_perm(request.membership, Perm.VIEW_DASHBOARD):  # type: ignore[attr-defined]
        return render(request, "organizations/employee_home.html")
    return render(request, "organizations/org_home.html")


@org_view(Perm.MANAGE_ORGANIZATION)
def org_settings(request: HttpRequest) -> HttpResponse:
    org = request.organization  # type: ignore[attr-defined]
    form = OrganizationForm(request.POST or None, instance=org)
    if request.method == "POST" and form.is_valid():
        form.save()
        log("client.modification", request=request, obj=org, champs=sorted(form.changed_data))
        messages.success(request, _("Fiche client enregistrée."))
        return redirect("organizations:settings", org_slug=org.slug)
    return render(request, "organizations/organization_form.html", {"form": form})


@org_view(Perm.MANAGE_MEMBERS)
def members(request: HttpRequest) -> HttpResponse:
    org = request.organization  # type: ignore[attr-defined]
    actor = request.membership  # type: ignore[attr-defined]
    rows = [
        (m, can_manage_member(actor, m), RoleForm(actor_role=actor.role, initial={"role": m.role}))
        for m in Membership.objects.filter(organization=org)
        .select_related("user")
        .order_by("-is_active", "user__email")
    ]
    invitations = Invitation.objects.for_org(org).filter(
        accepted_at__isnull=True, revoked_at__isnull=True
    )
    return render(
        request,
        "organizations/members.html",
        {
            "rows": rows,
            "invitations": invitations,
            "invite_form": InviteForm(actor_role=actor.role),
        },
    )


@require_POST
@org_view(Perm.MANAGE_MEMBERS)
def invite(request: HttpRequest) -> HttpResponse:
    actor = request.membership  # type: ignore[attr-defined]
    form = InviteForm(request.POST, actor_role=actor.role)
    if form.is_valid():
        try:
            services.invite(
                actor_membership=actor,
                email=form.cleaned_data["email"],
                role=form.cleaned_data["role"],
                request=request,
            )
            messages.success(request, _("Invitation envoyée."))
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
    else:
        messages.error(request, _("Invitation impossible : vérifiez l'adresse et le rôle."))
    return redirect("organizations:members", org_slug=request.organization.slug)  # type: ignore[attr-defined]


def _target(request: HttpRequest, pk: str) -> Membership:
    return get_object_or_404(Membership, pk=pk, organization=request.organization)  # type: ignore[attr-defined]


@require_POST
@org_view(Perm.MANAGE_MEMBERS)
def change_role(request: HttpRequest, pk: str) -> HttpResponse:
    actor = request.membership  # type: ignore[attr-defined]
    form = RoleForm(request.POST, actor_role=actor.role)
    if not form.is_valid():
        raise PermissionDenied
    services.change_role(
        actor_membership=actor,
        target=_target(request, pk),
        role=form.cleaned_data["role"],
        request=request,
    )
    messages.success(request, _("Rôle modifié."))
    return redirect("organizations:members", org_slug=request.organization.slug)  # type: ignore[attr-defined]


@require_POST
@org_view(Perm.MANAGE_MEMBERS)
def toggle_member(request: HttpRequest, pk: str) -> HttpResponse:
    target = _target(request, pk)
    services.set_member_active(
        actor_membership=request.membership,  # type: ignore[attr-defined]
        target=target,
        active=not target.is_active,
        request=request,
    )
    messages.success(request, _("Accès mis à jour."))
    return redirect("organizations:members", org_slug=request.organization.slug)  # type: ignore[attr-defined]


@require_POST
@org_view(Perm.MANAGE_MEMBERS)
def revoke_invitation(request: HttpRequest, pk: str) -> HttpResponse:
    invitation = get_object_or_404(
        Invitation.objects.for_org(request.organization),  # type: ignore[attr-defined]
        pk=pk,
    )
    services.revoke_invitation(
        actor_membership=request.membership,  # type: ignore[attr-defined]
        invitation=invitation,
        request=request,
    )
    messages.success(request, _("Invitation révoquée."))
    return redirect("organizations:members", org_slug=request.organization.slug)  # type: ignore[attr-defined]


def accept_invitation(request: HttpRequest, token: str) -> HttpResponse:
    """Vue publique : le lien reçu par e-mail. Le jeton n'est jamais journalisé."""
    invitation = services.find_invitation(token)
    if invitation is None:
        return render(request, "organizations/invitation_invalid.html", status=410)
    org_url = f"/o/{invitation.organization.slug}/"

    if request.user.is_authenticated:
        if request.user.email.lower() != invitation.email:  # type: ignore[union-attr]
            return render(
                request, "organizations/invitation_wrong_account.html", {"invitation": invitation}
            )
        if request.method == "POST":
            services.accept_invitation(invitation, user=request.user, request=request)
            messages.success(
                request,
                _("Vous avez rejoint l'espace %(org)s.") % {"org": invitation.organization.name},
            )
            return redirect(org_url)
        return render(request, "organizations/invitation_accept.html", {"invitation": invitation})

    if get_user_model().objects.filter(email__iexact=invitation.email).exists():
        return render(
            request,
            "organizations/invitation_login.html",
            {"invitation": invitation, "next": request.path},
        )

    form = AcceptInvitationForm(request.POST or None, email=invitation.email)
    if request.method == "POST" and form.is_valid():
        user = services.accept_invitation(
            invitation,
            full_name=form.cleaned_data["full_name"],
            password=form.cleaned_data["password1"],
            request=request,
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request, _("Compte créé. Configurez maintenant la double authentification.")
        )
        return redirect(org_url)
    return render(
        request, "organizations/invitation_signup.html", {"invitation": invitation, "form": form}
    )
