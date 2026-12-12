from django import forms

from .models import CollectionRequest, Purchase

ALLOWED_PROOF = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf")


class PurchaseForm(forms.ModelForm):
    """Remote payment: deposit or wallet, then proof of payment."""

    method = forms.ChoiceField(
        label="How did you pay?",
        choices=[(Purchase.Method.DEPOSIT, Purchase.Method.DEPOSIT.label),
                 (Purchase.Method.WALLET, Purchase.Method.WALLET.label)],
        widget=forms.RadioSelect, initial=Purchase.Method.DEPOSIT)
    fulfilment = forms.ChoiceField(
        label="Collect or delivery?", choices=Purchase.Fulfilment.choices,
        widget=forms.RadioSelect, initial=Purchase.Fulfilment.PICKUP)
    proof = forms.FileField(label="Proof of payment", help_text="Photo, screenshot or PDF of your deposit slip or wallet message.")

    class Meta:
        model = Purchase
        fields = ["buyer_name", "buyer_phone", "method", "fulfilment", "delivery_address", "proof"]
        labels = {"buyer_name": "Your name", "buyer_phone": "Your phone number",
                  "delivery_address": "Delivery address"}
        widgets = {"buyer_phone": forms.TextInput(attrs={"type": "tel", "placeholder": "08x xxx xxxx"})}

    def clean_proof(self):
        f = self.cleaned_data["proof"]
        if not f.name.lower().endswith(ALLOWED_PROOF):
            raise forms.ValidationError("Upload a photo (JPG, PNG) or a PDF.")
        return f

    def clean(self):
        data = super().clean()
        if data.get("fulfilment") == Purchase.Fulfilment.DELIVERY and not data.get("delivery_address"):
            self.add_error("delivery_address", "Tell us where to deliver.")
        return data


class CollectionRequestForm(forms.ModelForm):
    class Meta:
        model = CollectionRequest
        fields = ["photo1", "photo2", "photo3", "description", "category", "preference",
                  "name", "phone", "address", "fee_mode"]
        labels = {"photo1": "Photo of your item", "photo2": "Another photo (optional)",
                  "photo3": "Another photo (optional)", "preference": "How would you like to sell?",
                  "name": "Your name", "phone": "Phone number"}
        widgets = {
            "preference": forms.RadioSelect,
            "fee_mode": forms.RadioSelect,
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Brand, size, age and any faults"}),
            "phone": forms.TextInput(attrs={"type": "tel", "placeholder": "08x xxx xxxx"}),
        }
