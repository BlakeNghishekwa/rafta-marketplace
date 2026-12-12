import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile

User = get_user_model()


def normalise_phone(value):
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("264"):
        digits = "0" + digits[3:]
    return digits


class SignupForm(UserCreationForm):
    full_name = forms.CharField(label="Your name", max_length=120)
    phone = forms.CharField(label="Phone number", max_length=30,
                            widget=forms.TextInput(attrs={"type": "tel", "placeholder": "08x xxx xxxx"}))
    email = forms.EmailField(label="Email (optional)", required=False)
    kind = forms.ChoiceField(label="Account type", choices=Profile.Kind.choices,
                             widget=forms.RadioSelect, initial=Profile.Kind.PERSONAL)

    class Meta:
        model = User
        fields = ["full_name", "phone", "email", "kind"]

    def clean_phone(self):
        phone = normalise_phone(self.cleaned_data["phone"])
        if len(phone) < 9:
            raise forms.ValidationError("Enter a valid Namibian phone number.")
        if User.objects.filter(username=phone).exists():
            raise forms.ValidationError("An account with this number already exists. Log in instead.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["phone"]
        first, _, last = self.cleaned_data["full_name"].partition(" ")
        user.first_name, user.last_name = first, last
        user.email = self.cleaned_data.get("email", "")
        if commit:
            user.save()
            Profile.objects.update_or_create(
                user=user, defaults={"phone": user.username, "kind": self.cleaned_data["kind"]})
        return user


class PhoneLoginForm(AuthenticationForm):
    username = forms.CharField(label="Phone number",
                               widget=forms.TextInput(attrs={"type": "tel", "autofocus": True}))

    def clean_username(self):
        return normalise_phone(self.cleaned_data["username"])


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(label="Your name", max_length=120)
    email = forms.EmailField(required=False)

    class Meta:
        model = Profile
        fields = ["payout_details"]
        labels = {"payout_details": "Where should we pay you?"}
        widgets = {"payout_details": forms.Textarea(attrs={"rows": 3, "placeholder": "Bank, account number, or wallet number"})}
