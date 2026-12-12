from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.db.models import Avg
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offers_app.models import Offer
from reviews_app.models import Review


class BaseInfoView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "review_count": Review.objects.count(),
            "average_rating": self.average_rating(),
            "business_profile_count": self.business_profile_count(),
            "offer_count": Offer.objects.count(),
        })

    def average_rating(self):
        average = Review.objects.aggregate(avg=Avg("rating"))["avg"]
        if average is None:
            return 0.0
        return float(Decimal(str(average)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP))

    def business_profile_count(self):
        return get_user_model().objects.filter(type="business").count()
