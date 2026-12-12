"""Quick screens for the Rafta team at the warehouse counter. Everything else
(intake, pricing, payouts, shops) is in the Django admin at /team/admin/."""

from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalog.models import Item, RaftaSettings
from shops.models import FindRequest

from .models import CollectionRequest, Purchase


def find_item(code):
    code = (code or "").strip().upper().replace("RF-", "").replace("RF", "")
    return Item.objects.filter(pk=int(code)).first() if code.isdigit() else None


@staff_member_required
def dashboard(request):
    cfg = RaftaSettings.load()
    cutoff = timezone.now() - timedelta(days=cfg.price_review_days)
    review = [i for i in Item.objects.filter(status=Item.Status.LISTED, listed_at__lte=cutoff) if i.needs_price_review]
    return render(request, "staff/dashboard.html", {
        "to_inspect": Item.objects.filter(status__in=[Item.Status.RECEIVED, Item.Status.INSPECTED]).count(),
        "to_confirm": Purchase.objects.filter(status=Purchase.Status.PENDING).exclude(proof="").count(),
        "collections": CollectionRequest.objects.filter(status__in=["new", "booked"]).count(),
        "deliveries": Purchase.objects.filter(status=Purchase.Status.CONFIRMED, fulfilment="delivery").count(),
        "refunds": Purchase.objects.filter(status=Purchase.Status.REFUND_DUE).count(),
        "requests": FindRequest.objects.filter(status=FindRequest.Status.PENDING).count(),
        "review": review,
        "inventory": Item.objects.exclude(status__in=[Item.Status.SOLD, Item.Status.PAID_OUT, Item.Status.RETURNED])
                                 .select_related("category")[:100],
    })


@staff_member_required
def counter(request):
    item = None
    code = request.GET.get("code", "")
    if code:
        item = find_item(code)
        if not item:
            messages.error(request, f"No item found for {code}.")
    pending = Purchase.objects.filter(status=Purchase.Status.PENDING).exclude(proof="").select_related("item")
    ready = Purchase.objects.filter(status=Purchase.Status.CONFIRMED).select_related("item")
    refunds = Purchase.objects.filter(status=Purchase.Status.REFUND_DUE).select_related("item")
    return render(request, "staff/counter.html", {
        "item": item, "code": code,
        "item_purchases": item.purchases.filter(status__in=["pending", "confirmed"]) if item else [],
        "pending": pending, "ready": ready, "refunds": refunds,
    })


@staff_member_required
@require_POST
def purchase_action(request, pk, action):
    p = get_object_or_404(Purchase, pk=pk)
    try:
        if action == "confirm":
            p.confirm_payment(request.user)
            messages.success(request, f"Payment for {p.item.code} confirmed.")
        elif action == "reject":
            p.reject_payment(request.user)
            messages.success(request, f"Marked as not received. Call {p.buyer_name} on {p.buyer_phone}.")
        elif action == "complete":
            p.complete(request.user)
            verb = "dispatched" if p.fulfilment == "delivery" else "handed over"
            messages.success(request, f"{p.item.code} {verb}. Listing removed.")
        elif action == "refunded":
            p.status = Purchase.Status.REFUNDED
            p.handled_by = request.user
            p.save()
            messages.success(request, f"Refund to {p.buyer_name} recorded.")
        elif action == "delivered":
            p.status = Purchase.Status.DELIVERED
            p.save()
            messages.success(request, f"{p.item.code} marked as delivered.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect(request.POST.get("next") or "staff:counter")


@staff_member_required
@require_POST
def walk_in_sale(request):
    item = find_item(request.POST.get("code"))
    if not item:
        messages.error(request, "Item number not found.")
        return redirect("staff:counter")
    try:
        amount = Decimal(request.POST.get("amount") or item.price or 0)
    except InvalidOperation:
        amount = item.price or Decimal("0")
    p = Purchase.objects.create(
        item=item, buyer_name=request.POST.get("buyer_name") or "Walk in buyer",
        buyer_phone=request.POST.get("buyer_phone", ""), method=Purchase.Method.CASH,
        amount_paid=amount, notes=f"Paid by {request.POST.get('paid_by', 'cash')} at the counter",
    )
    try:
        p.complete(request.user)
        messages.success(request, f"{item.code} sold at the counter. Listing removed.")
    except ValueError as e:
        p.delete()
        messages.error(request, str(e))
    return redirect("staff:counter")
