from decimal import Decimal

from django.contrib import admin, messages
from django.db.models import Sum
from django.utils.html import format_html

from catalog.models import Item

from .models import CollectionRequest, Purchase, WalletEntry


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ["item", "buyer_name", "buyer_phone", "method", "fulfilment", "status", "proof_link", "created_at"]
    list_filter = ["status", "method", "fulfilment"]
    search_fields = ["buyer_name", "buyer_phone", "item__name", "item__id"]
    raw_id_fields = ["item", "buyer"]
    actions = ["confirm", "complete", "mark_delivered", "mark_refunded"]

    @admin.display(description="Proof")
    def proof_link(self, obj):
        return format_html('<a href="{}" target="_blank">View</a>', obj.proof.url) if obj.proof else "–"

    @admin.action(description="Money received (confirm payment)")
    def confirm(self, request, qs):
        for p in qs.filter(status=Purchase.Status.PENDING):
            p.confirm_payment(request.user)

    @admin.action(description="Hand over / dispatch (removes listing)")
    def complete(self, request, qs):
        for p in qs:
            try:
                p.complete(request.user)
            except ValueError as e:
                self.message_user(request, f"{p.item.code}: {e}", messages.ERROR)

    @admin.action(description="Delivered")
    def mark_delivered(self, request, qs):
        qs.filter(status=Purchase.Status.DISPATCHED).update(status=Purchase.Status.DELIVERED)

    @admin.action(description="Refund paid")
    def mark_refunded(self, request, qs):
        qs.filter(status=Purchase.Status.REFUND_DUE).update(status=Purchase.Status.REFUNDED)


@admin.register(WalletEntry)
class WalletEntryAdmin(admin.ModelAdmin):
    list_display = ["created_at", "seller", "kind", "amount", "item", "note"]
    list_filter = ["kind"]
    search_fields = ["seller__username", "seller__first_name", "note"]
    raw_id_fields = ["seller", "item"]
    actions = ["pay_out_balance"]

    @admin.action(description="Record payout of full balance for these sellers")
    def pay_out_balance(self, request, qs):
        sellers = {e.seller for e in qs}
        for s in sellers:
            bal = WalletEntry.balance_for(s)
            if bal > 0:
                WalletEntry.objects.create(seller=s, kind=WalletEntry.Kind.PAYOUT, amount=-bal,
                                           note=f"Paid by {request.user.get_username()}")
                # Mark this seller's sold consignment items as paid out.
                Item.objects.filter(seller=s, status=Item.Status.SOLD, deal=Item.Deal.CONSIGNMENT
                                    ).update(status=Item.Status.PAID_OUT)
                self.message_user(request, f"Payout of N$ {bal} recorded for {s}.")

    def changelist_view(self, request, extra_context=None):
        resp = super().changelist_view(request, extra_context)
        try:
            qs = resp.context_data["cl"].queryset
            owed = WalletEntry.objects.aggregate(t=Sum("amount"))["t"] or Decimal("0")
            resp.context_data["title"] = f"Seller wallets · total owed to sellers N$ {owed}"
        except (AttributeError, KeyError):
            pass
        return resp


@admin.register(CollectionRequest)
class CollectionRequestAdmin(admin.ModelAdmin):
    list_display = ["created_at", "name", "phone", "category", "preference", "fee_mode", "status", "pickup_at", "pic"]
    list_filter = ["status", "preference"]
    list_editable = ["status", "pickup_at"]
    search_fields = ["name", "phone", "description", "address"]
    actions = ["to_item"]

    @admin.display(description="Photo")
    def pic(self, obj):
        return format_html('<a href="{0}" target="_blank"><img src="{0}" style="height:44px;border-radius:6px"></a>',
                           obj.photo1.url) if obj.photo1 else "–"

    @admin.action(description="Collected: create inventory items")
    def to_item(self, request, qs):
        for r in qs.exclude(status=CollectionRequest.Status.COLLECTED):
            if not r.category:
                self.message_user(request, f"Set a category for {r} first.", messages.WARNING)
                continue
            Item.objects.create(
                name=r.description[:120], category=r.category, description=r.description,
                seller=r.user, seller_name=r.name, seller_phone=r.phone,
                arrival=Item.Arrival.COLLECTION, collection_fee_mode=r.fee_mode)
            r.status = CollectionRequest.Status.COLLECTED
            r.save()
            self.message_user(request, f"Item created for {r.name}. Inspect, price and photograph it.")
