from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from sales.forms import PurchaseForm

from .models import Category, Item

STATIC_PAGES = {
    "how-it-works": "How it works",
    "help": "Help and FAQ",
    "contact": "Contact Rafta",
    "about": "About Rafta",
    "terms": "Terms and conditions",
    "privacy": "Privacy policy",
    "refunds": "Refund policy",
    "delivery": "Delivery policy",
    "consignment": "Consignment terms",
    "shop-terms": "Shop subscription terms",
    "prohibited": "Prohibited items",
}


def listed():
    return Item.objects.filter(status=Item.Status.LISTED).select_related("category").prefetch_related("photos")


def home(request):
    return render(request, "catalog/home.html", {
        "latest": listed()[:8],
        "categories": Category.objects.all()[:6],
    })


SORTS = {
    "new": ("-listed_at", "Newest"),
    "low": ("price", "Price: low to high"),
    "high": ("-price", "Price: high to low"),
}


def browse(request):
    items = listed()
    q = request.GET.get("q", "").strip()
    cat_slug = request.GET.get("category", "")
    grade = request.GET.get("grade", "")
    sort = request.GET.get("sort", "new")
    category = None

    if q:
        items = items.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat_slug:
        category = Category.objects.filter(slug=cat_slug).first()
        if category:
            items = items.filter(category=category)
    if grade in Item.Grade.values:
        items = items.filter(grade=grade)
    for key, field in (("min", "price__gte"), ("max", "price__lte")):
        val = request.GET.get(key, "")
        if val.isdigit():
            items = items.filter(**{field: int(val)})
    items = items.order_by(SORTS.get(sort, SORTS["new"])[0])

    return render(request, "catalog/browse.html", {
        "items": items[:60],
        "q": q,
        "category": category,
        "categories": Category.objects.all(),
        "grades": Item.Grade.choices,
        "grade": grade,
        "sort": sort,
        "sorts": [(k, v[1]) for k, v in SORTS.items()],
        "min": request.GET.get("min", ""),
        "max": request.GET.get("max", ""),
    })


def item_detail(request, pk):
    item = get_object_or_404(Item.objects.select_related("category").prefetch_related("photos"), pk=pk)
    if item.status not in (Item.Status.LISTED, Item.Status.SOLD, Item.Status.PAID_OUT):
        raise Http404
    initial = {}
    if request.user.is_authenticated:
        initial["buyer_name"] = request.user.get_full_name()
        initial["buyer_phone"] = getattr(getattr(request.user, "profile", None), "phone", "")
    similar = listed().filter(category=item.category).exclude(pk=item.pk)[:4]
    return render(request, "catalog/item.html", {
        "item": item,
        "form": PurchaseForm(initial=initial),
        "similar": similar,
    })


def page(request, slug):
    from .models import RaftaSettings
    from .pages import DRAFT, PAGES

    data = PAGES.get(slug)
    if not data:
        raise Http404
    cfg = RaftaSettings.load()
    values = {
        "collection_days": cfg.collection_days, "warehouse_address": cfg.warehouse_address,
        "opening_hours": cfg.opening_hours, "phone": cfg.phone,
    }
    sections = [(h, [p.format(**values) for p in paras]) for h, paras in data["sections"]]
    return render(request, "catalog/page.html", {
        "title": data["title"], "sections": sections, "draft": DRAFT if data.get("draft") else "",
    })
