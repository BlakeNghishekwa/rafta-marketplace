from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Item

from .forms import CollectionRequestForm, PurchaseForm
from .models import Purchase, WalletEntry


@require_POST
def pay(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if not item.is_available:
        messages.error(request, "Sorry, this item has already gone.")
        return redirect(item)
    form = PurchaseForm(request.POST, request.FILES)
    if form.is_valid():
        purchase = form.save(commit=False)
        purchase.item = item
        if request.user.is_authenticated:
            purchase.buyer = request.user
        purchase.save()
        request.session.setdefault("purchases", []).append(purchase.pk)
        request.session.modified = True
        return redirect("sales:thanks", pk=purchase.pk)
    return render(request, "catalog/item.html", {"item": item, "form": form, "similar": [], "open_pay": True})


def thanks(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    if pk not in request.session.get("purchases", []) and purchase.buyer != request.user:
        return redirect("catalog:home")
    return render(request, "sales/thanks.html", {"p": purchase})


def sell(request):
    form = CollectionRequestForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        req = form.save(commit=False)
        if request.user.is_authenticated:
            req.user = request.user
        req.save()
        messages.success(request, "Request sent. The Rafta team will call you to arrange the pickup.")
        return redirect("sales:sell")
    if request.method == "GET" and request.user.is_authenticated:
        form.initial.update({
            "name": request.user.get_full_name(),
            "phone": getattr(getattr(request.user, "profile", None), "phone", ""),
        })
    return render(request, "sales/sell.html", {"form": form})


@login_required
def my_items(request):
    items = Item.objects.filter(seller=request.user).prefetch_related("photos")
    selected = items.filter(pk=request.GET.get("item")).first() if request.GET.get("item") else items.first()
    return render(request, "sales/my_items.html", {"items": items, "selected": selected, "tab": "items"})


@login_required
def wallet(request):
    entries = WalletEntry.objects.filter(seller=request.user).select_related("item")
    return render(request, "sales/wallet.html", {
        "balance": WalletEntry.balance_for(request.user),
        "entries": entries[:50],
        "tab": "wallet",
    })


@login_required
def my_purchases(request):
    purchases = Purchase.objects.filter(buyer=request.user).select_related("item")
    return render(request, "sales/my_purchases.html", {"purchases": purchases, "tab": "purchases"})
