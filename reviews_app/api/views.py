from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated

from reviews_app.models import Review
from .serializers import ReviewListFilterSerializer, ReviewSerializer


class ReviewListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ReviewSerializer
    pagination_class = None

    def get_queryset(self):
        params = self.get_filter_params()
        queryset = self.apply_filters(Review.objects.all(), params)
        return queryset.order_by(params.get("ordering", "-updated_at"))

    def get_filter_params(self):
        serializer = ReviewListFilterSerializer(data=self.request.query_params)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def apply_filters(self, queryset, params):
        if "business_user_id" in params:
            queryset = queryset.filter(business_user_id=params["business_user_id"])
        if "reviewer_id" in params:
            queryset = queryset.filter(reviewer_id=params["reviewer_id"])
        return queryset
