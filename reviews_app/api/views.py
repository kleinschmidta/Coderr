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
    pagination_class = None

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsCustomerUser()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ReviewCreateSerializer
        return ReviewSerializer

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
            queryset = queryset.filter(
                business_user_id=params["business_user_id"])
        if "reviewer_id" in params:
            queryset = queryset.filter(reviewer_id=params["reviewer_id"])
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = serializer.save(reviewer=request.user)
        return Response(
            ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewDetailView(UpdateAPIView, DestroyAPIView):
    queryset = Review.objects.all()
    serializer_class = ReviewUpdateSerializer
    permission_classes = [IsAuthenticated, IsReviewCreator]
    http_method_names = ["patch", "delete", "options"]

    def update(self, request, *args, **kwargs):
        review = self.get_object()
        serializer = self.get_serializer(
            review, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ReviewSerializer(review).data)
