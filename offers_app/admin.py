from django.contrib import admin

from .models import Offer, OfferDetail


class OfferDetailInline(admin.TabularInline):
    """Shows the offer details (basic, standard, premium) inside an offer."""

    model = OfferDetail
    extra = 0


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    """Admin for offers including their details."""

    list_display = ("id", "title", "user", "updated_at")
    search_fields = ("title", "description")
    inlines = (OfferDetailInline,)
