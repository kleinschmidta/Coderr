from django.db import transaction
from rest_framework import serializers

from offers_app.models import Offer, OfferDetail


class OfferDetailSerializer(serializers.ModelSerializer):
    """Serialize a single offer detail with the price as a number."""

    price = serializers.DecimalField(
        max_digits=10, decimal_places=2, coerce_to_string=False)

    class Meta:
        model = OfferDetail
        fields = (
            "id",
            "title",
            "revisions",
            "delivery_time_in_days",
            "price",
            "features",
            "offer_type",
        )
        read_only_fields = ("id",)


class OfferCreateSerializer(serializers.ModelSerializer):
    """Create an offer together with exactly three details."""

    details = OfferDetailSerializer(many=True)

    class Meta:
        model = Offer
        fields = ("id", "title", "image", "description", "details")
        read_only_fields = ("id",)

    def validate_details(self, details):
        """Require exactly three details."""
        if len(details) != 3:
            raise serializers.ValidationError(
                "An offer must contain exactly three details.")
        return details

    def create(self, validated_data):
        """Create the offer for the requesting user and its details."""
        details_data = validated_data.pop("details")
        user = self.context["request"].user
        offer = Offer.objects.create(user=user, **validated_data)
        for detail_data in details_data:
            OfferDetail.objects.create(offer=offer, **detail_data)
        return offer


class OfferListFilterSerializer(serializers.Serializer):
    """Validate the query parameters of the offer list."""

    creator_id = serializers.IntegerField(required=False, min_value=1)
    min_price = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2, min_value=0)
    max_delivery_time = serializers.IntegerField(required=False, min_value=1)
    ordering = serializers.ChoiceField(
        required=False,
        choices=["min_price", "-min_price", "updated_at", "-updated_at"],
        allow_blank=True,
    )
    search = serializers.CharField(required=False, allow_blank=True)
    page_size = serializers.IntegerField(required=False, min_value=1)


class OfferListSerializer(serializers.ModelSerializer):
    """Offer list entry with detail links, minimums and creator."""

    details = serializers.SerializerMethodField()
    min_price = serializers.SerializerMethodField()
    min_delivery_time = serializers.SerializerMethodField()
    user_details = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = (
            "id",
            "user",
            "title",
            "image",
            "description",
            "created_at",
            "updated_at",
            "details",
            "min_price",
            "min_delivery_time",
            "user_details",
        )

    def get_details(self, obj):
        """Return id and relative URL of each detail."""
        return [
            {"id": detail.id, "url": f"/offerdetails/{detail.id}/"}
            for detail in obj.details.all()
        ]

    def get_min_price(self, obj):
        """Return the lowest price of all details."""
        prices = (detail.price for detail in obj.details.all())
        return min(prices, default=None)

    def get_min_delivery_time(self, obj):
        """Return the shortest delivery time of all details."""
        days = (detail.delivery_time_in_days for detail in obj.details.all())
        return min(days, default=None)

    def get_user_details(self, obj):
        """Return name and username of the creator."""
        return {
            "first_name": obj.user.first_name,
            "last_name": obj.user.last_name,
            "username": obj.user.username,
        }


class OfferRetrieveSerializer(OfferListSerializer):
    """Single offer with absolute detail URLs, without creator."""

    class Meta(OfferListSerializer.Meta):
        fields = (
            "id",
            "user",
            "title",
            "image",
            "description",
            "created_at",
            "updated_at",
            "details",
            "min_price",
            "min_delivery_time",
        )

    def get_details(self, obj):
        """Return id and absolute URL of each detail."""
        request = self.context["request"]
        return [
            {
                "id": detail.id,
                "url": request.build_absolute_uri(
                    f"/api/offerdetails/{detail.id}/"),
            }
            for detail in obj.details.all()
        ]


class OfferUpdateSerializer(serializers.ModelSerializer):
    """Update an offer partially; details are matched by their offer_type."""

    details = OfferDetailSerializer(many=True, required=False)

    class Meta:
        model = Offer
        fields = ("id", "title", "image", "description", "details")
        read_only_fields = ("id",)

    def validate_details(self, details):
        """Ensure each detail names a unique, existing offer_type."""
        offer_types = [detail.get("offer_type") for detail in details]
        if None in offer_types:
            raise serializers.ValidationError(
                "Each detail must contain an offer_type.")
        if len(offer_types) != len(set(offer_types)):
            raise serializers.ValidationError(
                "Each offer_type may only be given once.")
        existing_types = {
            detail.offer_type for detail in self.instance.details.all()}
        if not existing_types.issuperset(offer_types):
            raise serializers.ValidationError(
                "The offer has no detail with this offer_type.")
        return details

    @transaction.atomic
    def update(self, instance, validated_data):
        """Update the offer and its matched details in one transaction."""
        details_data = validated_data.pop("details", [])
        instance = super().update(instance, validated_data)
        details = {
            detail.offer_type: detail for detail in instance.details.all()}
        for detail_data in details_data:
            detail = details[detail_data["offer_type"]]
            OfferDetailSerializer().update(detail, detail_data)
        return instance
