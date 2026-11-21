from rest_framework import serializers

from reviews_app.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = (
            "id",
            "business_user",
            "reviewer",
            "rating",
            "description",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class ReviewListFilterSerializer(serializers.Serializer):
    ORDERING_CHOICES = ("updated_at", "-updated_at", "rating", "-rating")

    business_user_id = serializers.IntegerField(required=False)
    reviewer_id = serializers.IntegerField(required=False)
    ordering = serializers.ChoiceField(
        choices=ORDERING_CHOICES, required=False)
