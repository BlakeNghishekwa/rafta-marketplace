import secrets
from datetime import date

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I mix-ups


def new_code():
    return "RFT-" + "".join(secrets.choice(CODE_ALPHABET) for _ in range(5))


class Shop(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shops")
    staff = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="shop_staff")
    name = models.CharField(max_length=120)
    town = models.CharField(max_length=60, default="Windhoek")
    address = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    opening_hours = models.CharField(max_length=120, blank=True)
    categories = models.ManyToManyField(Category, blank=True, help_text="Requests in these categories reach the shop.")
    approved = models.BooleanField(default=False, help_text="Rafta team approves new shops.")
    paid_until = models.DateField(null=True, blank=True, help_text="Subscription paid up to this date.")
    plan = models.CharField(max_length=40, default="[PLAN NAME]")

    def __str__(self):
        return self.name

    @property
    def subscription_active(self):
        return self.approved and self.paid_until is not None and self.paid_until >= date.today()

    def can_use(self, user):
        return user == self.owner or self.staff.filter(pk=user.pk).exists()


class FindRequest(models.Model):
    """Find it for me: a buyer's photo of what they want. No account needed;
    the buyer reaches their offers through a private link."""

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for moderation"
        OPEN = "open", "Sent to shops"
        ACCEPTED = "accepted", "Offer accepted"
        CLOSED = "closed", "Closed"
        REMOVED = "removed", "Removed by Rafta"

    token = models.CharField(max_length=32, unique=True, default=secrets.token_urlsafe, editable=False)
    photo = models.ImageField(upload_to="requests/")
    what = models.CharField("what is it?", max_length=150)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    town = models.CharField(max_length=60, default="Windhoek")
    phone = models.CharField(max_length=30)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    declined_by = models.ManyToManyField(Shop, blank=True, related_name="declined_requests")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.what} ({self.town})"

    def get_absolute_url(self):
        return reverse("shops:request_status", args=[self.token])


class Offer(models.Model):
    class Condition(models.TextChoices):
        NEW = "new", "New"
        SECOND_HAND = "second_hand", "Second hand"

    request = models.ForeignKey(FindRequest, on_delete=models.CASCADE, related_name="offers")
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="offers")
    price = models.DecimalField("price (N$)", max_digits=10, decimal_places=2)
    condition = models.CharField(max_length=12, choices=Condition.choices, default=Condition.NEW)
    valid_until = models.DateField()
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    code = models.CharField(max_length=12, unique=True, null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    redeemed_at = models.DateTimeField(null=True, blank=True)
    redeemed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["price"]
        unique_together = [("request", "shop")]

    def __str__(self):
        return f"{self.shop} offer on {self.request}"

    @property
    def expired(self):
        return self.valid_until < timezone.localdate()

    def accept(self):
        while True:
            code = new_code()
            if not Offer.objects.filter(code=code).exists():
                break
        self.code = code
        self.accepted_at = timezone.now()
        self.save()
        self.request.status = FindRequest.Status.ACCEPTED
        self.request.save()
        return code

    def redeem(self, user):
        if self.redeemed_at:
            raise ValueError("This code has already been used.")
        if self.expired:
            raise ValueError("This code has expired.")
        self.redeemed_at = timezone.now()
        self.redeemed_by = user
        self.save()
