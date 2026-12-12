from rest_framework import status
from rest_framework.generics import (
    DestroyAPIView,
    ListCreateAPIView,
    UpdateAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from reviews_app.models import Review
from .permissions import IsCustomerUser, IsReviewCreator
from .serializers import (
    ReviewCreateSerializer,
    ReviewListFilterSerializer,
    ReviewSerializer,
    ReviewUpdateSerializer,
)


class ReviewListCreateView(ListCreateAPIView):
    """List reviews with filters and ordering; customers create them."""

    pagination_class = None

    def get_permissions(self):
        """Allow only customers to create; anyone may list."""
        if self.request.method == "POST":
            return [IsAuthenticated(), IsCustomerUser()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        """Use the create serializer for POST, else the read one."""
        if self.request.method == "POST":
            return ReviewCreateSerializer
        return ReviewSerializer

    def get_queryset(self):
        """Return reviews filtered and ordered by the query."""
        params = self.get_filter_params()
        queryset = self.apply_filters(Review.objects.all(), params)
        return queryset.order_by(params.get("ordering", "-updated_at"))

    def get_filter_params(self):
        """Validate the query parameters (400 if invalid)."""
        serializer = ReviewListFilterSerializer(data=self.request.query_params)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def apply_filters(self, queryset, params):
        """Filter by business user and reviewer if given."""
        if "business_user_id" in params:
            queryset = queryset.filter(
                business_user_id=params["business_user_id"])
        if "reviewer_id" in params:
            queryset = queryset.filter(reviewer_id=params["reviewer_id"])
        return queryset

    def create(self, request, *args, **kwargs):
        """Create the review for the requesting user and return it."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # The reviewer is always the logged-in user, never the request body.
        review = serializer.save(reviewer=request.user)
        return Response(
            ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewDetailView(UpdateAPIView, DestroyAPIView):
    """Update or delete a review; only its creator may do so."""

    queryset = Review.objects.all()
    serializer_class = ReviewUpdateSerializer
    permission_classes = [IsAuthenticated, IsReviewCreator]
    http_method_names = ["patch", "delete", "options"]

    def update(self, request, *args, **kwargs):
        """Update rating and/or description and return the review."""
        review = self.get_object()
        serializer = self.get_serializer(
            review, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ReviewSerializer(review).data)
