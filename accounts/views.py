from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileForm, SignupForm
from .models import Profile


def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:home")
    form = SignupForm(request.POST or None, initial={"kind": request.GET.get("kind", "personal")})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        if user.profile.is_shop:
            return redirect("shops:shop_setup")
        messages.success(request, "Welcome to Rafta.")
        return redirect("accounts:home")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def home(request):
    if request.user.is_staff:
        return redirect("staff:dashboard")
    profile, _ = Profile.objects.get_or_create(user=request.user, defaults={"phone": request.user.username})
    if profile.is_shop:
        return redirect("shops:dashboard")
    return redirect("sales:my_items")


@login_required
def settings_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user, defaults={"phone": request.user.username})
    form = ProfileForm(request.POST or None, instance=profile, initial={
        "full_name": request.user.get_full_name(), "email": request.user.email})
    if request.method == "POST" and form.is_valid():
        form.save()
        first, _, last = form.cleaned_data["full_name"].partition(" ")
        request.user.first_name, request.user.last_name = first, last
        request.user.email = form.cleaned_data["email"]
        request.user.save()
        messages.success(request, "Details saved.")
        return redirect("accounts:settings")
    return render(request, "accounts/settings.html", {"form": form, "tab": "settings"})
