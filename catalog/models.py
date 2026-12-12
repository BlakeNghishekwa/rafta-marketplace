from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class RaftaSettings(models.Model):
    """One row of business details the Rafta team edits in the admin."""

    phone = models.CharField(max_length=30, default="[PHONE NUMBER]")
    whatsapp = models.CharField(
        max_length=30, default="", blank=True,
        help_text="International format without +, e.g. 26481xxxxxxx",
    )
    email = models.EmailField(blank=True)
    warehouse_address = models.CharField(max_length=200, default="[ADDRESS], Windhoek")
    opening_hours = models.CharField(max_length=200, default="[OPENING HOURS]")
    bank_details = models.TextField(
        default="Bank: [BANK]\nAccount name: [ACCOUNT NAME]\nAccount number: [ACCOUNT NUMBER]\nBranch: [BRANCH]",
        help_text="Shown on every product page for deposits.",
    )
    wallet_details = models.TextField(
        default="Send to [WALLET NUMBER] via eWallet, EasyWallet or PayToday",
        help_text="Shown on every product page for wallet payments.",
    )
    commission_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0"),
        help_text="Rafta fee on consignment sales, as a percent. Replace with your formula.",
    )
    collection_days = models.PositiveIntegerField(
        default=7, help_text="Days a paid buyer has to collect.")
    price_review_days = models.PositiveIntegerField(
        default=60, help_text="Days unsold before an item goes to price review.")

    class Meta:
        verbose_name = "Rafta settings"
        verbose_name_plural = "Rafta settings"

    def __str__(self):
        return "Rafta settings"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:browse") + f"?category={self.slug}"


class Item(models.Model):
    class Arrival(models.TextChoices):
        WALK_IN = "walk_in", "Walk in"
        COLLECTION = "collection", "Rafta collection"
        ONLINE = "online", "Submitted online"

    class Deal(models.TextChoices):
        UNDECIDED = "undecided", "Not agreed yet"
        OUTRIGHT = "outright", "Bought outright"
        CONSIGNMENT = "consignment", "Consignment"

    class Grade(models.TextChoices):
        NEW = "new", "New"
        LIKE_NEW = "like_new", "Like new"
        VERY_GOOD = "very_good", "Very good"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"

    class Status(models.TextChoices):
        RECEIVED = "received", "Received"
        INSPECTED = "inspected", "Inspected"
        LISTED = "listed", "Listed"
        SOLD = "sold", "Sold"
        PAID_OUT = "paid_out", "Paid out"
        RETURNED = "returned", "Returned to seller"

    class FeeMode(models.TextChoices):
        NONE = "none", "No collection fee"
        UPFRONT = "upfront", "Paid upfront"
        DEDUCT = "deduct", "Deduct from sale"

    PIPELINE = [Status.RECEIVED, Status.INSPECTED, Status.LISTED, Status.SOLD, Status.PAID_OUT]

    name = models.CharField(max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    description = models.TextField(blank=True, help_text="Brand, size, age, faults and marks.")
    grade = models.CharField(max_length=20, choices=Grade.choices, default=Grade.GOOD)
    price = models.DecimalField("listing price (N$)", max_digits=10, decimal_places=2, null=True, blank=True)

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="items_for_sale",
        help_text="Link to a seller account so they can track the item.",
    )
    seller_name = models.CharField(max_length=120, blank=True)
    seller_phone = models.CharField(max_length=30, blank=True)
    arrival = models.CharField(max_length=20, choices=Arrival.choices, default=Arrival.WALK_IN)
    deal = models.CharField(max_length=20, choices=Deal.choices, default=Deal.UNDECIDED)
    purchase_cost = models.DecimalField(
        "paid to seller (outright, N$)", max_digits=10, decimal_places=2, null=True, blank=True)
    collection_fee = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0"))
    collection_fee_mode = models.CharField(max_length=10, choices=FeeMode.choices, default=FeeMode.NONE)

    shelf = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RECEIVED)
    faults = models.TextField("inspection notes", blank=True)
    market_new_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    market_similar_price = models.DecimalField(
        "similar on Facebook", max_digits=10, decimal_places=2, null=True, blank=True)
    market_rafta_price = models.DecimalField(
        "sold on Rafta before", max_digits=10, decimal_places=2, null=True, blank=True)

    received_at = models.DateTimeField(default=timezone.now)
    listed_at = models.DateTimeField(null=True, blank=True)
    sold_at = models.DateTimeField(null=True, blank=True)
    price_reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-listed_at", "-received_at"]

    def __str__(self):
        return f"{self.code} {self.name}"

    @property
    def code(self):
        return f"RF-{self.pk:04d}" if self.pk else "RF-new"

    def get_absolute_url(self):
        return reverse("catalog:item", args=[self.pk])

    @property
    def is_available(self):
        return self.status == self.Status.LISTED

    @property
    def main_photo(self):
        return self.photos.first()

    @property
    def days_listed(self):
        if not self.listed_at:
            return None
        start = self.price_reviewed_at or self.listed_at
        return (timezone.now() - start).days

    @property
    def needs_price_review(self):
        days = self.days_listed
        return (
            self.status == self.Status.LISTED
            and days is not None
            and days >= RaftaSettings.load().price_review_days
        )

    def stage_index(self):
        try:
            return self.PIPELINE.index(self.status)
        except ValueError:
            return -1

    def timeline(self):
        idx = self.stage_index()
        notes = {
            "received": "Logged at the Rafta warehouse",
            "inspected": "Checked, cleaned and price agreed with you",
            "listed": "Live on Rafta for buyers to see",
            "sold": "A buyer has paid and collected",
            "paid_out": "Your money has been paid to you",
        }
        return [
            {"label": s.label, "note": notes[s.value], "done": i <= idx, "last": i == len(self.PIPELINE) - 1}
            for i, s in enumerate(self.PIPELINE)
        ]

    def list_now(self):
        self.status = self.Status.LISTED
        if not self.listed_at:
            self.listed_at = timezone.now()

    def collect_by(self):
        return timezone.now() + timedelta(days=RaftaSettings.load().collection_days)


def item_photo_path(instance, filename):
    return f"items/{instance.item_id}/{filename}"


class ItemPhoto(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to=item_photo_path)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"Photo for {self.item.code}"
