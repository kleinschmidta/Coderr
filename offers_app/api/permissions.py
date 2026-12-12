from rest_framework.permissions import SAFE_METHODS, BasePermission

from orders_app.api.permissions import IsBusinessUser


__all__ = ["IsBusinessUser", "IsOfferOwnerOrReadOnly"]


class IsOfferOwnerOrReadOnly(BasePermission):
    """Allow write access to an offer only for the user who created it."""

    def has_object_permission(self, request, view, obj):
        """Allow reading for everyone, writing only for the owner."""
        return request.method in SAFE_METHODS or obj.user_id == request.user.id
