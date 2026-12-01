from django import forms

from cyberup.core.forms import OrgModelForm

from .models import Action


class ActionForm(OrgModelForm):
    class Meta:
        model = Action
        fields = ["title", "description", "priority", "status", "owner", "due_date"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3}), "due_date": forms.DateInput()}
