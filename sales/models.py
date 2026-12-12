from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone

from catalog.models import Category, Item, RaftaSettings


def proof_path(instance, filename):
    return f"proofs/{instance.item_id}/{filename}"


class Purchase(models.Model):
    """A buyer paying for a warehouse item. Nothing is reserved: the first
    confirmed buyer to collect (or be dispatched to) gets the item."""

    class Method(models.TextChoices):
        DEPOSIT = "deposit", "Bank deposit"
        WALLET = "wallet", "Wallet (eWallet, EasyWallet, PayToday)"
        CASH = "cash", "Cash at the warehouse"

    class Fulfilment(models.TextChoices):
        PICKUP = "pickup", "Collect from warehouse"
        DELIVERY = "delivery", "Delivery"

    class Status(models.TextChoices):
        PENDING = "pending", "Payment to check"
        CONFIRMED = "confirmed", "Payment confirmed"
        REJECTED = "rejected", "Payment not received"
        COLLECTED = "collected", "Collected"
        DISPATCHED = "dispatched", "Out for delivery"
        DELIVERED = "delivered", "Delivered"
        REFUND_DUE = "refund_due", "Refund due (item already gone)"
        REFUNDED = "refunded", "Refunded"

    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="purchases")
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="purchases")
    buyer_name = models.CharField(max_length=120)
    buyer_phone = models.CharField(max_length=30)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.DEPOSIT)
    fulfilment = models.CharField(max_length=10, choices=Fulfilment.choices, default=Fulfilment.PICKUP)
    delivery_address = models.CharField(max_length=250, blank=True)
    delivery_fee = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Set by the team: depends on distance and vehicle size.")
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    proof = models.FileField(upload_to=proof_path, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.item.code} to {self.buyer_name} ({self.get_status_display()})"

    @property
    def reference(self):
        return self.item.code

    # ----- team actions -------------------------------------------------

    def confirm_payment(self, user=None):
        self.status = self.Status.CONFIRMED
        self.confirmed_at = timezone.now()
        self.handled_by = user
        self.save()

    def reject_payment(self, user=None):
        self.status = self.Status.REJECTED
        self.handled_by = user
        self.save()

    @transaction.atomic
    def complete(self, user=None):
        """Hand over or dispatch: removes the listing, flags other payers for
        a refund and credits the seller's wallet for consignment items."""
        item = Item.objects.select_for_update().get(pk=self.item_id)
        if item.status != Item.Status.LISTED:
            raise ValueError(f"{item.code} is no longer available.")
        if self.status not in (self.Status.CONFIRMED, self.Status.PENDING) or (
            self.status == self.Status.PENDING and self.method != self.Method.CASH
        ):
            raise ValueError("Confirm the payment before handing over.")

        now = timezone.now()
        self.status = (
            self.Status.DISPATCHED if self.fulfilment == self.Fulfilment.DELIVERY else self.Status.COLLECTED
        )
        self.confirmed_at = self.confirmed_at or now
        self.completed_at = now
        self.handled_by = user
        self.save()

        item.status = Item.Status.SOLD
        item.sold_at = now
        item.save()

        # Anyone else who paid for the same item gets a full refund.
        others = item.purchases.exclude(pk=self.pk).filter(
            status__in=[self.Status.PENDING, self.Status.CONFIRMED])
        others.update(status=self.Status.REFUND_DUE)

        if item.deal == Item.Deal.CONSIGNMENT and item.seller_id:
            WalletEntry.credit_sale(item, self.amount_paid or item.price or Decimal("0"))
        return self


class WalletEntry(models.Model):
    class Kind(models.TextChoices):
        SALE = "sale", "Item sold"
        RAFTA_FEE = "rafta_fee", "Rafta fee"
        COLLECTION_FEE = "collection_fee", "Collection fee"
        PAYOUT = "payout", "Payout to you"
        ADJUSTMENT = "adjustment", "Adjustment"

    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wallet")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.SET_NULL, related_name="wallet_entries")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Positive adds, negative subtracts.")
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name_plural = "wallet entries"

    def __str__(self):
        return f"{self.get_kind_display()} {self.amount}"

    @classmethod
    def balance_for(cls, user):
        return cls.objects.filter(seller=user).aggregate(t=Sum("amount"))["t"] or Decimal("0")

    @classmethod
    def credit_sale(cls, item, sale_price):
        """Seller share = sale price minus Rafta fee minus any deducted
        collection fee. Swap the fee line for your own formula."""
        cfg = RaftaSettings.load()
        fee = (sale_price * cfg.commission_percent / Decimal("100")).quantize(Decimal("0.01"))
        cls.objects.create(seller=item.seller, item=item, kind=cls.Kind.SALE, amount=sale_price,
                           note=f"{item.code} {item.name}")
        if fee:
            cls.objects.create(seller=item.seller, item=item, kind=cls.Kind.RAFTA_FEE, amount=-fee)
        if item.collection_fee_mode == Item.FeeMode.DEDUCT and item.collection_fee:
            cls.objects.create(seller=item.seller, item=item, kind=cls.Kind.COLLECTION_FEE,
                               amount=-item.collection_fee)


class CollectionRequest(models.Model):
    """A seller asking Rafta to pick an item up."""

    class Preference(models.TextChoices):
        OUTRIGHT = "outright", "Sell it to Rafta"
        CONSIGNMENT = "consignment", "Rafta sells it for me"
        EITHER = "either", "Not sure yet"

    class Status(models.TextChoices):
        NEW = "new", "New"
        BOOKED = "booked", "Pickup booked"
        COLLECTED = "collected", "Collected"
        DECLINED = "declined", "Declined"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    description = models.TextField("what are you selling?")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    preference = models.CharField(max_length=12, choices=Preference.choices, default=Preference.EITHER)
    address = models.CharField("pickup address", max_length=250)
    fee_mode = models.CharField(
        "collection fee", max_length=10,
        choices=[(Item.FeeMode.UPFRONT, "Pay the fee upfront"), (Item.FeeMode.DEDUCT, "Deduct it from the sale")],
        default=Item.FeeMode.DEDUCT)
    photo1 = models.ImageField(upload_to="collections/")
    photo2 = models.ImageField(upload_to="collections/", blank=True)
    photo3 = models.ImageField(upload_to="collections/", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    pickup_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Collection for {self.name} ({self.get_status_display()})"
