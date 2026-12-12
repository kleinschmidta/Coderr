from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin for reviews with a filter for the rating."""

    list_display = ("id", "business_user", "reviewer", "rating", "updated_at")
    list_filter = ("rating",)
    search_fields = ("description",)
