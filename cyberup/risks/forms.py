from django import forms

from cyberup.core.forms import OrgModelForm

from .models import Risk


class RiskForm(OrgModelForm):
    class Meta:
        model = Risk
        fields = [
            "title",
            "description",
            "category",
            "threat",
            "scope",
            "likelihood",
            "impact",
            "treatment",
            "residual_likelihood",
            "residual_impact",
            "owner",
            "review_date",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "review_date": forms.DateInput(),
        }

    def clean_treatment(self) -> str:
        treatment = self.cleaned_data["treatment"]
        # L'acceptation d'un risque est une validation réservée (bouton dédié).
        if treatment == Risk.Treatment.ACCEPT and (
            self.instance.pk is None or self.instance.treatment != Risk.Treatment.ACCEPT
        ):
            raise forms.ValidationError(
                "L'acceptation se fait avec le bouton « Accepter le risque » (dirigeant)."
            )
        return treatment
