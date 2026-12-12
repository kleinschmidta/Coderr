from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.db.models import Avg
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offers_app.models import Offer
from reviews_app.models import Review


class BaseInfoView(APIView):
    """Return platform statistics; public, no login required."""

    # No authentication at all, so even an invalid token cannot cause a 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        """Collect review, rating, business profile and offer counts."""
        return Response({
            "review_count": Review.objects.count(),
            "average_rating": self.average_rating(),
            "business_profile_count": self.business_profile_count(),
            "offer_count": Offer.objects.count(),
        })

    def average_rating(self):
        """Return the average rating rounded half up to one decimal."""
        average = Review.objects.aggregate(avg=Avg("rating"))["avg"]
        if average is None:
            return 0.0
        # Via str to Decimal avoids float artefacts, e.g. 4.25 -> 4.3.
        return float(Decimal(str(average)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP))

    def business_profile_count(self):
        """Count all users of type business."""
        return get_user_model().objects.filter(type="business").count()
