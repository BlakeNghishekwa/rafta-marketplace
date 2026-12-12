from django.conf import settings
from django.db import models


class Profile(models.Model):
    class Kind(models.TextChoices):
        PERSONAL = "personal", "Personal (buy and sell)"
        SHOP = "shop", "Shop"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=30, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PERSONAL)
    payout_details = models.TextField(
        blank=True, help_text="Bank account or wallet number for seller payouts.")

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_kind_display()})"

    @property
    def is_shop(self):
        return self.kind == self.Kind.SHOP
