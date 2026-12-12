from rest_framework import serializers

from orders_app.models import Order


class OrderCreateSerializer(serializers.Serializer):
    offer_detail_id = serializers.IntegerField()


class OrderSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(
        max_digits=10, decimal_places=2, coerce_to_string=False)

    class Meta:
        model = Order
        fields = (
            "id",
            "customer_user",
            "business_user",
            "title",
            "revisions",
            "delivery_time_in_days",
            "price",
            "features",
            "offer_type",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class OrderUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("status",)

    def validate(self, attrs):
        self.check_unknown_fields()
        if "status" not in attrs:
            raise serializers.ValidationError(
                {"status": "This field is required."})
        return attrs

    def check_unknown_fields(self):
        unknown = set(self.initial_data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError(
                f"Unzulässige Felder: {', '.join(sorted(unknown))}")
