from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm
from cyberup.organizations.models import Membership

from . import services
from .models import Acknowledgment, Policy, PolicyTemplate, PolicyVersion
from .rendering import render_markdown


def _policy(request: OrgRequest, pk: str) -> Policy:
    return get_object_or_404(
        Policy.objects.for_org(request.organization).filter(is_archived=False), pk=pk
    )


def _versions(
    request: OrgRequest, policy: Policy
) -> tuple[PolicyVersion | None, PolicyVersion | None]:
    versions = PolicyVersion.objects.for_org(request.organization).filter(policy=policy)
    published = versions.filter(status=PolicyVersion.Status.PUBLISHED).first()
    pending = versions.filter(status__in=["draft", "approved"]).first()
    return published, pending


@org_view(Perm.READ_POLICIES)
def policy_list(request: OrgRequest) -> HttpResponse:
    org = request.organization
    editor = has_perm(request.membership, Perm.EDIT_POLICIES)
    members = Membership.objects.filter(organization=org, is_active=True).count()
    acked = set(
        Acknowledgment.objects.for_org(org)
        .filter(user=request.user)
        .values_list("version_id", flat=True)
    )
    rows = []
    for policy in Policy.objects.for_org(org).filter(is_archived=False):
        published, pending = _versions(request, policy)
        if not editor and published is None:
            continue
        ack_count = (
            Acknowledgment.objects.for_org(org).filter(version=published).count()
            if published
            else 0
        )
        rows.append(
            {
                "policy": policy,
                "published": published,
                "pending": pending if editor else None,
                "acked": published is not None and published.pk in acked,
                "ack_rate": f"{ack_count} / {members}" if editor and published else "",
            }
        )
    return render(
        request,
        "policies/policy_list.html",
        {
            "rows": rows,
            "editor": editor,
            "templates": PolicyTemplate.objects.all() if editor else [],
        },
    )


@org_view(Perm.READ_POLICIES)
def policy_detail(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    published, pending = _versions(request, policy)
    editor = has_perm(request.membership, Perm.EDIT_POLICIES)
    if published is None and not editor:
        raise Http404
    acked = (
        published is not None
        and Acknowledgment.objects.for_org(request.organization)
        .filter(version=published, user=request.user)
        .exists()
    )
    return render(
        request,
        "policies/policy_detail.html",
        {
            "policy": policy,
            "published": published,
            "published_html": render_markdown(published.body) if published else "",
            "pending": pending if editor else None,
            "pending_html": render_markdown(pending.body) if editor and pending else "",
            "acked": acked,
            "editor": editor,
            "can_validate": has_perm(request.membership, Perm.VALIDATE),
        },
    )


@require_POST
@org_view(Perm.EDIT_POLICIES)
def policy_create(request: OrgRequest) -> HttpResponse:
    template = None
    if request.POST.get("template"):
        template = get_object_or_404(PolicyTemplate, pk=request.POST["template"])
    title = request.POST.get("title", "").strip()[:200]
    if template is None and not title:
        messages.error(request, _("Choisissez un modèle ou saisissez un titre."))
        return redirect("policies:list", org_slug=request.organization.slug)
    policy = services.create_from_template(
        membership=request.membership, template=template, title=title, request=request
    )
    return redirect("policies:detail", org_slug=request.organization.slug, pk=policy.pk)


@org_view(Perm.EDIT_POLICIES)
def version_edit(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    _published, pending = _versions(request, policy)
    if pending is None or not pending.is_editable:
        raise Http404
    if request.method == "POST":
        services.update_draft(version=pending, body=request.POST.get("body", ""), request=request)
        messages.success(request, _("Brouillon enregistré."))
        return redirect("policies:detail", org_slug=request.organization.slug, pk=policy.pk)
    return render(request, "policies/version_form.html", {"policy": policy, "version": pending})


@require_POST
@org_view(Perm.EDIT_POLICIES)
def version_new(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    services.new_version(membership=request.membership, policy=policy, request=request)
    return redirect("policies:edit", org_slug=request.organization.slug, pk=policy.pk)


@require_POST
@org_view(Perm.VALIDATE)
def version_approve(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    _published, pending = _versions(request, policy)
    if pending is None:
        raise Http404
    services.approve(membership=request.membership, version=pending, request=request)
    messages.success(request, _("Version approuvée."))
    return redirect("policies:detail", org_slug=request.organization.slug, pk=policy.pk)


@require_POST
@org_view(Perm.VALIDATE)
def version_publish(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    _published, pending = _versions(request, policy)
    if pending is None:
        raise Http404
    services.publish(version=pending, request=request)
    messages.success(request, _("Version publiée : les membres peuvent en prendre connaissance."))
    return redirect("policies:detail", org_slug=request.organization.slug, pk=policy.pk)


@require_POST
@org_view(Perm.READ_POLICIES)
def acknowledge(request: OrgRequest, pk: str) -> HttpResponse:
    policy = _policy(request, pk)
    published, _pending = _versions(request, policy)
    if published is None:
        raise Http404
    services.acknowledge(membership=request.membership, version=published, request=request)
    messages.success(request, _("Prise de connaissance enregistrée."))
    return redirect("policies:detail", org_slug=request.organization.slug, pk=policy.pk)
