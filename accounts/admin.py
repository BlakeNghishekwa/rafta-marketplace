from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import Profile

User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


admin.site.unregister(User)


@admin.register(User)
class RaftaUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = ["username", "first_name", "last_name", "kind", "is_staff"]
    search_fields = ["username", "first_name", "last_name", "email"]

    @admin.display(description="Type")
    def kind(self, obj):
        return getattr(getattr(obj, "profile", None), "get_kind_display", lambda: "–")()
