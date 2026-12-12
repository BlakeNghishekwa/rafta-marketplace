from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import FindRequest, Offer, Shop

TOWNS = ["Windhoek", "Swakopmund", "Walvis Bay", "Oshakati", "Ongwediva", "Rundu", "Katima Mulilo",
         "Otjiwarongo", "Keetmanshoop", "Rehoboth", "Other"]


class FindRequestForm(forms.ModelForm):
    town = forms.ChoiceField(label="Your town", choices=[(t, t) for t in TOWNS])

    class Meta:
        model = FindRequest
        fields = ["photo", "what", "category", "town", "phone"]
        labels = {"photo": "Add a photo", "what": "What is it?", "phone": "Your phone number"}
        help_texts = {"photo": "A clear picture or a screenshot works best.",
                      "phone": "We send shop offers to you by SMS or WhatsApp."}
        widgets = {
            "what": forms.TextInput(attrs={"placeholder": "e.g. Samsung phone charger, 25W"}),
            "phone": forms.TextInput(attrs={"type": "tel", "placeholder": "08x xxx xxxx"}),
        }


VALID_CHOICES = [(3, "3 days"), (7, "7 days"), (14, "14 days")]


class OfferForm(forms.ModelForm):
    valid_days = forms.TypedChoiceField(label="Offer valid for", choices=VALID_CHOICES, coerce=int, initial=7)

    class Meta:
        model = Offer
        fields = ["price", "condition", "note"]
        labels = {"note": "Note for the buyer (optional)"}

    def save(self, commit=True):
        offer = super().save(commit=False)
        offer.valid_until = timezone.localdate() + timedelta(days=self.cleaned_data["valid_days"])
        if commit:
            offer.save()
        return offer


class RedeemForm(forms.Form):
    code = forms.CharField(label="Rafta code", max_length=12,
                           widget=forms.TextInput(attrs={"placeholder": "RFT-XXXXX", "autocapitalize": "characters"}))

    def clean_code(self):
        c = self.cleaned_data["code"].strip().upper().replace(" ", "")
        if not c.startswith("RFT-"):
            c = "RFT-" + c.removeprefix("RFT")
        return c


class ShopProfileForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = ["name", "town", "address", "phone", "opening_hours", "categories"]
        widgets = {"categories": forms.CheckboxSelectMultiple}
        labels = {"categories": "Categories you stock"}
