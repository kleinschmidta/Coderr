from django.db.models import Min, Q
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated

from offers_app.models import Offer, OfferDetail
from .pagination import OfferPagination
from .permissions import IsBusinessUser, IsOfferOwnerOrReadOnly
from .serializers import (
    OfferCreateSerializer,
    OfferDetailSerializer,
    OfferListFilterSerializer,
    OfferListSerializer,
    OfferRetrieveSerializer,
    OfferUpdateSerializer,
)


class OfferListCreateView(ListCreateAPIView):
    """List offers with filters, ordering and pagination; create offers."""

    pagination_class = OfferPagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsBusinessUser()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return OfferCreateSerializer
        return OfferListSerializer

    def get_queryset(self):
        params = self.get_filter_params()
        queryset = Offer.objects.select_related("user").prefetch_related(
            "details")
        queryset = self.apply_search(self.apply_filters(queryset, params),
                                     params.get("search"))
        ordering = params.get("ordering") or "-updated_at"
        return self.apply_ordering(queryset, ordering)

    def get_filter_params(self):
        serializer = OfferListFilterSerializer(data=self.request.query_params)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def apply_filters(self, queryset, params):
        if params.get("creator_id"):
            queryset = queryset.filter(user_id=params["creator_id"])
        if params.get("min_price"):
            queryset = queryset.filter(
                details__price__gte=params["min_price"])
        max_days = params.get("max_delivery_time")
        if max_days:
            queryset = queryset.filter(
                details__delivery_time_in_days__lte=max_days)
        return queryset.distinct()

    def apply_search(self, queryset, search):
        if not search:
            return queryset
        return queryset.filter(
            Q(title__icontains=search) | Q(description__icontains=search))

    def apply_ordering(self, queryset, ordering):
        if ordering in {"min_price", "-min_price"}:
            queryset = queryset.annotate(min_price=Min("details__price"))
        return queryset.order_by(ordering)


class OfferRetrieveUpdateDestroyView(RetrieveUpdateDestroyAPIView):
    queryset = Offer.objects.prefetch_related("details")
    serializer_class = OfferRetrieveSerializer
    permission_classes = [IsAuthenticated, IsOfferOwnerOrReadOnly]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return OfferUpdateSerializer
        return self.serializer_class


class OfferDetailRetrieveView(RetrieveAPIView):
    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]
