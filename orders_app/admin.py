from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Admin for orders with filters for status and offer type."""

    list_display = (
        "id",
        "title",
        "customer_user",
        "business_user",
        "status",
        "price",
        "created_at",
    )
    list_filter = ("status", "offer_type")
    search_fields = ("title",)
