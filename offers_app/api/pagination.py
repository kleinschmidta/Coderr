from rest_framework.pagination import PageNumberPagination


class OfferPagination(PageNumberPagination):
    """Page number pagination whose page size can be set via ?page_size=."""

    page_size_query_param = "page_size"
