import segno
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from .forms import FindRequestForm, OfferForm, RedeemForm, ShopProfileForm
from .models import FindRequest, Offer, Shop


# ----- buyer side ------------------------------------------------------

def for_shops(request):
    return render(request, "shops/for_shops.html")


def find(request):
    form = FindRequestForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        req = form.save()
        messages.success(request, "Request sent. Keep this page: your offers will appear here.")
        return redirect(req)
    return render(request, "shops/find.html", {"form": form})


def request_status(request, token):
    req = get_object_or_404(FindRequest, token=token)
    accepted = req.offers.filter(code__isnull=False).select_related("shop").first()
    qr = None
    if accepted:
        qr = mark_safe(segno.make(accepted.code, error="m").svg_inline(scale=6, dark="#14201B", border=2))
    offers = req.offers.filter(valid_until__gte=timezone.localdate()).select_related("shop")
    return render(request, "shops/request_status.html", {"req": req, "offers": offers, "accepted": accepted, "qr": qr})


@require_POST
def accept_offer(request, token, offer_id):
    req = get_object_or_404(FindRequest, token=token)
    offer = get_object_or_404(Offer, pk=offer_id, request=req)
    if req.offers.filter(code__isnull=False).exists():
        messages.error(request, "You have already accepted an offer for this request.")
    elif offer.expired:
        messages.error(request, "That offer has expired.")
    else:
        offer.accept()
        messages.success(request, "Offer accepted. Show your Rafta code at the shop.")
    return redirect(req)


# ----- shop side -------------------------------------------------------

def get_shop(request):
    shop = Shop.objects.filter(Q(owner=request.user) | Q(staff=request.user)).distinct().first()
    return shop


def shop_required(view):
    @login_required
    def wrapper(request, *args, **kwargs):
        shop = get_shop(request)
        if not shop:
            return redirect("shops:shop_setup")
        if not shop.subscription_active:
            return render(request, "shops/inactive.html", {"shop": shop})
        return view(request, shop, *args, **kwargs)
    return wrapper


@login_required
def shop_setup(request):
    shop = get_shop(request)
    if shop and not shop.can_use(request.user):
        return redirect("catalog:home")
    form = ShopProfileForm(request.POST or None, instance=shop)
    if request.method == "POST" and form.is_valid():
        s = form.save(commit=False)
        if not shop:
            s.owner = request.user
        s.save()
        form.save_m2m()
        messages.success(request, "Shop profile saved." if shop else
                         "Shop registered. Rafta will contact you to activate your subscription.")
        return redirect("shops:dashboard")
    return render(request, "shops/setup.html", {"form": form, "shop": shop})


def incoming(shop):
    return (FindRequest.objects.filter(status=FindRequest.Status.OPEN, category__in=shop.categories.all())
            .exclude(declined_by=shop).exclude(offers__shop=shop).select_related("category"))


@shop_required
def dashboard(request, shop):
    month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    offers = shop.offers.all()
    stats = {
        "new": incoming(shop).count(),
        "sent": offers.filter(created_at__gte=month).count(),
        "redeemed": offers.filter(redeemed_at__gte=month).count(),
    }
    return render(request, "shops/dashboard.html", {
        "shop": shop, "stats": stats, "requests": incoming(shop)[:30],
        "redeem_form": RedeemForm(), "tab": "requests",
    })


@shop_required
def reply(request, shop, pk):
    req = get_object_or_404(FindRequest, pk=pk, status=FindRequest.Status.OPEN)
    form = OfferForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        offer = form.save(commit=False)
        offer.request, offer.shop = req, shop
        offer.save()
        messages.success(request, "Offer sent to the buyer.")
        return redirect("shops:dashboard")
    return render(request, "shops/reply.html", {"shop": shop, "req": req, "form": form})


@shop_required
@require_POST
def decline(request, shop, pk):
    req = get_object_or_404(FindRequest, pk=pk)
    req.declined_by.add(shop)
    return redirect("shops:dashboard")


@shop_required
def redeem(request, shop):
    form = RedeemForm(request.POST or None)
    result = None
    if request.method == "POST" and form.is_valid():
        offer = Offer.objects.filter(code=form.cleaned_data["code"], shop=shop).select_related("request").first()
        if not offer:
            messages.error(request, "Code not found for your shop.")
        elif request.POST.get("confirm"):
            try:
                offer.redeem(request.user)
                messages.success(request, f"Code {offer.code} redeemed. Sell at N$ {offer.price}.")
                return redirect("shops:dashboard")
            except ValueError as e:
                messages.error(request, str(e))
        else:
            result = offer
    return render(request, "shops/redeem.html", {"shop": shop, "form": form, "offer": result, "tab": "redeem"})


@shop_required
def my_offers(request, shop):
    offers = shop.offers.select_related("request").order_by("-created_at")[:60]
    totals = shop.offers.aggregate(
        sent=Count("pk"), accepted=Count("pk", filter=Q(code__isnull=False)),
        redeemed=Count("pk", filter=Q(redeemed_at__isnull=False)))
    return render(request, "shops/offers.html", {"shop": shop, "offers": offers, "totals": totals, "tab": "offers"})
