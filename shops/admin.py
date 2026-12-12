from datetime import date, timedelta

from django.contrib import admin
from django.utils.html import format_html

from .models import FindRequest, Offer, Shop


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ["name", "town", "owner", "approved", "paid_until", "active", "plan"]
    list_filter = ["approved", "town"]
    search_fields = ["name", "owner__username", "phone"]
    filter_horizontal = ["categories", "staff"]
    raw_id_fields = ["owner"]
    actions = ["approve", "extend_month"]

    @admin.display(boolean=True, description="Active")
    def active(self, obj):
        return obj.subscription_active

    @admin.action(description="Approve shop")
    def approve(self, request, qs):
        qs.update(approved=True)

    @admin.action(description="Subscription paid: add one month")
    def extend_month(self, request, qs):
        for s in qs:
            start = max(s.paid_until or date.today(), date.today())
            s.paid_until = start + timedelta(days=30)
            s.save()


class OfferInline(admin.TabularInline):
    model = Offer
    extra = 0
    fields = ["shop", "price", "condition", "valid_until", "code", "redeemed_at"]
    readonly_fields = ["code", "redeemed_at"]


@admin.register(FindRequest)
class FindRequestAdmin(admin.ModelAdmin):
    list_display = ["created_at", "pic", "what", "category", "town", "phone", "status", "offer_count"]
    list_filter = ["status", "category", "town"]
    search_fields = ["what", "phone"]
    inlines = [OfferInline]
    actions = ["approve", "remove"]

    @admin.display(description="Photo")
    def pic(self, obj):
        return format_html('<a href="{0}" target="_blank"><img src="{0}" style="height:44px;border-radius:6px"></a>', obj.photo.url)

    @admin.display(description="Offers")
    def offer_count(self, obj):
        return obj.offers.count()

    @admin.action(description="Approve: send to shops")
    def approve(self, request, qs):
        qs.filter(status=FindRequest.Status.PENDING).update(status=FindRequest.Status.OPEN)

    @admin.action(description="Remove (fake or inappropriate)")
    def remove(self, request, qs):
        qs.update(status=FindRequest.Status.REMOVED)


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ["request", "shop", "price", "valid_until", "code", "accepted_at", "redeemed_at"]
    list_filter = ["shop"]
    search_fields = ["code", "shop__name", "request__what"]
