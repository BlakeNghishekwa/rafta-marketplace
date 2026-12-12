# Rafta

Namibia's managed second hand marketplace: warehouse listings, Find it for me
requests answered by subscribed shops, seller tracking and a team counter.
Built with Python and Django, mobile first.

Payments at launch: **cash at the warehouse, bank deposits and wallets**
(eWallet, EasyWallet, PayToday). Buyers upload or show proof, the team
confirms it. No online gateway yet.

## Run it on your computer

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac or Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # demo items, shop and logins (local only)
python manage.py runserver
```

Open http://127.0.0.1:8000

| Who | Where | Login |
|---|---|---|
| Rafta team | /team/ | `team` / `rafta-demo-123` |
| Demo seller | /account/login/ | `0811111111` / `rafta-demo-123` |
| Demo shop | /account/login/ | `0812222222` / `rafta-demo-123` |

Run the tests: `python manage.py test`

## Where things are

| Area | URL | Code |
|---|---|---|
| Homepage, browse, product page | `/`, `/browse/`, `/item/<id>/` | `catalog/` |
| Proof of payment upload | on the product page | `sales/views.py`, `sales/forms.py` |
| Sell with Rafta, collection requests | `/sell/` | `sales/` |
| Seller: my items, wallet, purchases | `/account/items/`, `/account/wallet/` | `sales/` |
| Find it for me, offers, Rafta code | `/find/` | `shops/` |
| Shop dashboard, redeem code | `/shop/` | `shops/` |
| Team overview and counter | `/team/`, `/team/counter/` | `sales/staff.py` |
| Intake, pricing, payouts, shops, moderation | `/team/admin/` | each app's `admin.py` |
| Info and legal page text | `/info/<page>/` | `catalog/pages.py` |
| Colours and layout | | `static/css/rafta.css` |

## Business rules built in

* Items are never reserved. The first buyer with a **confirmed** payment to
  collect (or be dispatched to) gets the item. Anyone else who paid moves to
  *Refunds due* automatically.
* The listing disappears the moment the team hands over or dispatches.
* Cash at the counter: *Walk in sale* on `/team/counter/`.
* Consignment sales credit the seller's wallet: sale price minus the Rafta
  fee minus any collection fee the seller chose to have deducted. Record
  payouts in the admin under *Wallet entries* (action: *Record payout*).
* Items listed 60 days or more show under *Price review* on `/team/`.
* Find it for me requests wait for moderation, then reach shops that stock
  that category and have an active subscription. Shop prices are only valid
  with an unused, unexpired Rafta code.

## Before going live

1. In `/team/admin/` → *Rafta settings*: phone, WhatsApp, address, hours,
   bank details, wallet number and your fee (`commission_percent`). The fee
   calculation is in `sales/models.py`, `WalletEntry.credit_sale`, if your
   formula is more than a percentage.
2. Add your real categories, and delete the demo data (or start from an empty
   database without running `seed_demo`).
3. Replace every `[PLACEHOLDER]` in `catalog/pages.py` and have the legal pages
   reviewed.
4. Set environment variables on the server:
   `RAFTA_SECRET_KEY` (long random text), `RAFTA_DEBUG=0`,
   `RAFTA_ALLOWED_HOSTS=yourdomain.com`, `RAFTA_CSRF_ORIGINS=https://yourdomain.com`.
5. `python manage.py collectstatic`, serve `/static/` and `/media/` from the
   host, and switch to PostgreSQL when traffic grows.
6. Create the real team login: `python manage.py createsuperuser`.

## Later

Online payment gateway, direct wallet withdrawals, SMS or WhatsApp
notifications for offers, the real logo, shop plans and pricing.
