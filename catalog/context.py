from .models import Category, RaftaSettings


def rafta(request):
    """Business details and categories available in every template."""
    return {
        "rafta": RaftaSettings.load(),
        "nav_categories": Category.objects.all(),
    }
