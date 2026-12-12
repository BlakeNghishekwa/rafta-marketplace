"""python manage.py seed_demo

Creates categories, a team login, a demo seller, a demo shop and a few
listed items with placeholder photos, so you can click through every page.
Safe to run more than once. Do NOT run on the live site.
"""

import io
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw

from accounts.models import Profile
from catalog.models import Category, Item, ItemPhoto, RaftaSettings
from shops.models import FindRequest, Shop

CATEGORIES = ["Electronics", "Phones", "Appliances", "Furniture", "Clothing", "Vehicle parts", "Tools", "Other"]

ITEMS = [
    ("Two door fridge, 300 litre", "Appliances", "good", 3200, Item.Deal.OUTRIGHT, "A-03"),
    ("Three seater couch", "Furniture", "very_good", 2500, Item.Deal.CONSIGNMENT, "C-01"),
    ("Smartphone 128 GB", "Phones", "like_new", 2900, Item.Deal.CONSIGNMENT, "S-12"),
    ("Office desk", "Furniture", "fair", 650, Item.Deal.OUTRIGHT, "C-04"),
    ("Microwave oven", "Appliances", "good", 700, Item.Deal.CONSIGNMENT, "A-07"),
    ("Cordless drill set", "Tools", "very_good", 900, Item.Deal.OUTRIGHT, "T-02"),
]


def placeholder(text, colour):
    img = Image.new("RGB", (800, 800), colour)
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, 760, 760], outline=(255, 255, 255), width=6)
    d.text((70, 380), text, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Load demo data for trying Rafta locally."

    def handle(self, *args, **opts):
        User = get_user_model()
        RaftaSettings.load()

        cats = {}
        for i, name in enumerate(CATEGORIES):
            cats[name], _ = Category.objects.get_or_create(
                slug=name.lower().replace(" ", "-"), defaults={"name": name, "order": i})

        team, created = User.objects.get_or_create(username="team", defaults={"is_staff": True, "is_superuser": True, "first_name": "Rafta team"})
        if created:
            team.set_password("rafta-demo-123")
            team.save()

        seller, created = User.objects.get_or_create(username="0811111111", defaults={"first_name": "Demo", "last_name": "Seller"})
        if created:
            seller.set_password("rafta-demo-123")
            seller.save()
        Profile.objects.get_or_create(user=seller, defaults={"phone": seller.username})

        owner, created = User.objects.get_or_create(username="0812222222", defaults={"first_name": "Demo", "last_name": "Shop"})
        if created:
            owner.set_password("rafta-demo-123")
            owner.save()
        Profile.objects.update_or_create(user=owner, defaults={"phone": owner.username, "kind": Profile.Kind.SHOP})
        shop, _ = Shop.objects.get_or_create(owner=owner, defaults={
            "name": "Demo Electronics", "town": "Windhoek", "approved": True,
            "paid_until": date.today() + timedelta(days=30)})
        shop.categories.set([cats["Electronics"], cats["Phones"], cats["Appliances"]])

        colours = [(31, 77, 58), (176, 78, 21), (43, 92, 138), (90, 70, 50), (60, 60, 60), (120, 40, 60)]
        if not Item.objects.exists():
            for i, (name, cat, grade, price, deal, shelf) in enumerate(ITEMS):
                item = Item.objects.create(
                    name=name, category=cats[cat], grade=grade, price=Decimal(price), deal=deal, shelf=shelf,
                    seller=seller if deal == Item.Deal.CONSIGNMENT else None,
                    seller_name="Demo Seller", seller_phone=seller.username,
                    description="Demo listing. Replace with the real inspection notes.",
                    status=Item.Status.LISTED, listed_at=timezone.now() - timedelta(days=i * 13))
                photo = ItemPhoto(item=item)
                photo.image.save(f"demo-{item.pk}.jpg", placeholder(name, colours[i]), save=True)

        if not FindRequest.objects.exists():
            req = FindRequest(what="Samsung phone charger, 25W", category=cats["Phones"], town="Windhoek",
                              phone="0813333333", status=FindRequest.Status.OPEN)
            req.photo.save("demo-request.jpg", placeholder("Charger", (60, 60, 60)), save=True)

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready.\n"
            "  Team admin:  /team/  user 'team', password 'rafta-demo-123'\n"
            "  Seller:      phone 0811111111, password 'rafta-demo-123'\n"
            "  Shop:        phone 0812222222, password 'rafta-demo-123'"))
