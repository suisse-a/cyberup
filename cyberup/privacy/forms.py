from django import forms
from django.utils.translation import gettext_lazy as _

from cyberup.core.forms import OrgModelForm

from .models import ProcessingActivity

TEXTAREA = forms.Textarea(attrs={"rows": 2})


class ProcessingForm(OrgModelForm):
    class Meta:
        model = ProcessingActivity
        fields = [
            "name",
            "purpose",
            "role",
            "legal_basis",
            "data_subjects",
            "data_categories",
            "sensitive_data",
            "recipients",
            "transfers_outside_eu",
            "transfer_safeguards",
            "retention",
            "security_measures",
            "dpia",
            "owner",
            "status",
        ]
        widgets = {
            "purpose": TEXTAREA,
            "data_subjects": TEXTAREA,
            "data_categories": TEXTAREA,
            "recipients": TEXTAREA,
            "transfer_safeguards": TEXTAREA,
            "security_measures": TEXTAREA,
        }

    def clean(self) -> dict:
        data = super().clean() or {}
        if data.get("transfers_outside_eu") and not data.get("transfer_safeguards"):
            self.add_error(
                "transfer_safeguards",
                _("Précisez les garanties (clauses contractuelles types, décision d'adéquation…)."),
            )
        return data
