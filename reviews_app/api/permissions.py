from rest_framework.permissions import BasePermission

from orders_app.api.permissions import IsCustomerUser


__all__ = ["IsCustomerUser", "IsReviewCreator"]


class IsReviewCreator(BasePermission):
    """Allow access only to the user who wrote the review."""

    def has_object_permission(self, request, view, obj):
        """Check that the user wrote the review."""
        return obj.reviewer_id == request.user.id
