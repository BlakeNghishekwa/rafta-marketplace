from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html

from .models import Category, Item, ItemPhoto, RaftaSettings


@admin.register(RaftaSettings)
class RaftaSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not RaftaSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "order"]
    list_editable = ["order"]
    prepopulated_fields = {"slug": ["name"]}


class PhotoInline(admin.TabularInline):
    model = ItemPhoto
    extra = 4
    fields = ["image", "order", "preview"]
    readonly_fields = ["preview"]

    @admin.display(description="")
    def preview(self, obj):
        return format_html('<img src="{}" style="height:60px;border-radius:6px">', obj.image.url) if obj.pk else ""


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["code_col", "thumb", "name", "category", "deal", "shelf", "price", "status", "days_col", "seller_name"]
    list_filter = ["status", "deal", "category", "arrival", "grade"]
    search_fields = ["name", "seller_name", "seller_phone", "shelf", "id"]
    autocomplete_fields = ["seller"]
    inlines = [PhotoInline]
    actions = ["mark_inspected", "list_on_rafta", "mark_price_reviewed", "return_to_seller"]
    readonly_fields = ["code_col", "listed_at", "sold_at"]
    fieldsets = [
        ("1. Seller and item", {"fields": [
            "code_col", "arrival", ("seller_name", "seller_phone"), "seller", "name", "category", "shelf"]}),
        ("2. Inspection", {"fields": ["grade", "faults", "description"]}),
        ("Market check", {"fields": [("market_new_price", "market_similar_price", "market_rafta_price")]}),
        ("3. Deal and price", {"fields": [
            "deal", "price", "purchase_cost", ("collection_fee", "collection_fee_mode")]}),
        ("Status", {"fields": ["status", "received_at", "listed_at", "price_reviewed_at", "sold_at"]}),
    ]

    @admin.display(description="Item no", ordering="pk")
    def code_col(self, obj):
        return obj.code

    @admin.display(description="")
    def thumb(self, obj):
        p = obj.main_photo
        return format_html('<img src="{}" style="height:40px;width:40px;object-fit:cover;border-radius:6px">', p.image.url) if p else "–"

    @admin.display(description="Days listed")
    def days_col(self, obj):
        d = obj.days_listed
        if d is None:
            return "–"
        return format_html('<b style="color:#B04E15">{} (review)</b>', d) if obj.needs_price_review else d

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("photos").select_related("category")

    def save_model(self, request, obj, form, change):
        if obj.status == Item.Status.LISTED and not obj.listed_at:
            obj.listed_at = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.action(description="Mark as inspected")
    def mark_inspected(self, request, qs):
        qs.filter(status=Item.Status.RECEIVED).update(status=Item.Status.INSPECTED)

    @admin.action(description="List on Rafta (needs price and deal)")
    def list_on_rafta(self, request, qs):
        done, skipped = 0, []
        for item in qs:
            if not item.price or item.deal == Item.Deal.UNDECIDED or not item.photos.exists():
                skipped.append(item.code)
                continue
            item.list_now()
            item.save()
            done += 1
        if done:
            self.message_user(request, f"{done} item(s) listed.")
        if skipped:
            self.message_user(request, f"Not listed (add price, deal and a photo first): {', '.join(skipped)}",
                              messages.WARNING)

    @admin.action(description="Price agreed with seller today (restart 2 month clock)")
    def mark_price_reviewed(self, request, qs):
        qs.update(price_reviewed_at=timezone.now())

    @admin.action(description="Returned to seller")
    def return_to_seller(self, request, qs):
        qs.exclude(status__in=[Item.Status.SOLD, Item.Status.PAID_OUT]).update(status=Item.Status.RETURNED)
