from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Rafta team"
admin.site.site_title = "Rafta team"
admin.site.index_title = "Warehouse admin"

urlpatterns = [
    path("team/admin/", admin.site.urls),
    path("team/", include("sales.staff_urls")),
    path("account/", include("accounts.urls")),
    path("", include("sales.urls")),
    path("", include("shops.urls")),
    path("", include("catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
