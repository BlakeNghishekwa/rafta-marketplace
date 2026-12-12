import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Item, RaftaSettings
from shops.models import FindRequest, Offer, Shop

from .models import Purchase, WalletEntry

TMP = tempfile.mkdtemp()
GIF = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00\x00\x00\x00\x00,"
       b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")


@override_settings(MEDIA_ROOT=TMP)
class FlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        U = get_user_model()
        self.team = U.objects.create_user("team", password="x", is_staff=True)
        self.seller = U.objects.create_user("0811111111", password="x")
        self.cat = Category.objects.create(name="Phones", slug="phones")
        cfg = RaftaSettings.load()
        cfg.commission_percent = Decimal("20")
        cfg.save()
        self.item = Item.objects.create(
            name="Phone", category=self.cat, price=Decimal("1000"), deal=Item.Deal.CONSIGNMENT,
            seller=self.seller, collection_fee=Decimal("50"), collection_fee_mode=Item.FeeMode.DEDUCT)
        self.item.list_now()
        self.item.save()

    def proof(self):
        return SimpleUploadedFile("proof.png", GIF, content_type="image/gif")

    def test_public_pages_load(self):
        for url in ["/", "/browse/", "/browse/?q=phone", self.item.get_absolute_url(), "/find/", "/sell/",
                    "/shops/", "/info/help/", "/info/terms/", "/account/signup/", "/account/login/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_double_payment_first_to_collect_wins_and_wallet_credited(self):
        for name in ("A", "B"):
            r = self.client.post(reverse("sales:pay", args=[self.item.pk]), {
                "buyer_name": name, "buyer_phone": "0812345678", "method": "deposit",
                "fulfilment": "pickup", "proof": self.proof()})
            self.assertEqual(r.status_code, 302)
        a, b = Purchase.objects.order_by("pk")
        a.confirm_payment(self.team)
        b.confirm_payment(self.team)
        b.complete(self.team)  # B arrives first

        self.item.refresh_from_db()
        a.refresh_from_db()
        self.assertEqual(self.item.status, Item.Status.SOLD)
        self.assertEqual(a.status, Purchase.Status.REFUND_DUE)
        # 1000 sale - 20% fee - 50 collection fee
        self.assertEqual(WalletEntry.balance_for(self.seller), Decimal("750.00"))
        with self.assertRaises(ValueError):
            a.complete(self.team)
        # Sold item no longer accepts payments
        r = self.client.post(reverse("sales:pay", args=[self.item.pk]), {})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Purchase.objects.count(), 2)

    def test_unconfirmed_remote_payment_cannot_be_handed_over(self):
        p = Purchase.objects.create(item=self.item, buyer_name="A", buyer_phone="1", method="deposit")
        with self.assertRaises(ValueError):
            p.complete(self.team)

    def test_walk_in_sale_from_counter(self):
        self.client.force_login(self.team)
        r = self.client.post(reverse("staff:walk_in"), {"code": self.item.code, "paid_by": "cash"})
        self.assertEqual(r.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Item.Status.SOLD)
        self.assertEqual(self.client.get(reverse("staff:counter")).status_code, 200)
        self.assertEqual(self.client.get(reverse("staff:dashboard")).status_code, 200)

    def test_find_it_for_me_offer_code_redeem(self):
        U = get_user_model()
        owner = U.objects.create_user("0812222222", password="x")
        shop = Shop.objects.create(owner=owner, name="Shop", approved=True,
                                   paid_until=__import__("datetime").date.today())
        shop.categories.add(self.cat)

        r = self.client.post(reverse("shops:find"), {
            "photo": self.proof(), "what": "Charger", "category": self.cat.pk,
            "town": "Windhoek", "phone": "0813333333"})
        req = FindRequest.objects.get()
        self.assertRedirects(r, req.get_absolute_url())
        req.status = FindRequest.Status.OPEN
        req.save()

        self.client.force_login(owner)
        self.assertContains(self.client.get(reverse("shops:dashboard")), "Charger")
        self.client.post(reverse("shops:reply", args=[req.pk]), {"price": "150", "condition": "new", "valid_days": 7})
        offer = Offer.objects.get()

        self.client.logout()
        self.client.post(reverse("shops:accept_offer", args=[req.token, offer.pk]))
        offer.refresh_from_db()
        self.assertTrue(offer.code.startswith("RFT-"))
        self.assertContains(self.client.get(req.get_absolute_url()), offer.code)

        self.client.force_login(owner)
        self.client.post(reverse("shops:redeem"), {"code": offer.code[4:].lower(), "confirm": "1"})
        offer.refresh_from_db()
        self.assertIsNotNone(offer.redeemed_at)
        with self.assertRaises(ValueError):
            offer.redeem(owner)

    def test_signup_and_seller_pages(self):
        r = self.client.post(reverse("accounts:signup"), {
            "full_name": "New Person", "phone": "+264 81 999 0000", "kind": "personal",
            "password1": "a-long-pass-123", "password2": "a-long-pass-123"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(get_user_model().objects.filter(username="0819990000").exists())
        for name in ("sales:my_items", "sales:wallet", "sales:my_purchases", "accounts:settings"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
