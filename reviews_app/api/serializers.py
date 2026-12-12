from rest_framework import serializers

from reviews_app.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """Read-only representation of a review."""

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


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Validate a new review; the view sets the reviewer."""

    class Meta:
        model = Review
        fields = ("business_user", "rating", "description")

    def validate_business_user(self, user):
        """Allow reviews only for business users."""
        if user.type != "business":
            raise serializers.ValidationError(
                "Reviews can only be written for business users.")
        return user

    def validate(self, attrs):
        """Allow only one review per reviewer and business user."""
        reviewer = self.context["request"].user
        business_user = attrs["business_user"]
        if Review.objects.filter(
                reviewer=reviewer, business_user=business_user).exists():
            raise serializers.ValidationError(
                "You have already reviewed this business user.")
        return attrs


class ReviewUpdateSerializer(serializers.ModelSerializer):
    """Allow updating only rating and description."""

    class Meta:
        model = Review
        fields = ("rating", "description")

    def validate(self, attrs):
        """Reject fields other than rating and description."""
        unknown = set(self.initial_data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError(
                f"Unzulässige Felder: {', '.join(sorted(unknown))}")
        return attrs


class ReviewListFilterSerializer(serializers.Serializer):
    """Validate the query parameters of the review list."""

    ORDERING_CHOICES = ("updated_at", "-updated_at", "rating", "-rating")

    business_user_id = serializers.IntegerField(required=False)
    reviewer_id = serializers.IntegerField(required=False)
    ordering = serializers.ChoiceField(
        choices=ORDERING_CHOICES, required=False)
