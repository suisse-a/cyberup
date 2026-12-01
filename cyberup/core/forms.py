from typing import Any

from django import forms
from django.contrib.auth import get_user_model

from cyberup.core.permissions import Role


def member_users(organization: Any) -> Any:
    """Personnes pouvant porter un risque ou une action : membres actifs hors salariés."""
    return (
        get_user_model()
        .objects.filter(
            memberships__organization=organization,
            memberships__is_active=True,
        )
        .exclude(memberships__organization=organization, memberships__role=Role.SALARIE)
        .order_by("email")
        .distinct()
    )


class OrgModelForm(forms.ModelForm):
    """ModelForm dont les champs « owner » ne proposent que des membres du client."""

    owner_fields: tuple[str, ...] = ("owner",)

    def __init__(self, *args: Any, organization: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.organization = organization
        for name in self.owner_fields:
            if name in self.fields:
                self.fields[name].queryset = member_users(organization)  # type: ignore[attr-defined]
        for field in self.fields.values():
            if isinstance(field.widget, forms.DateInput):
                field.widget.input_type = "date"
                field.widget.format = "%Y-%m-%d"
