from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsProfileOwnerOrReadOnly(BasePermission):
    """Allow write access to a profile only for the user it belongs to."""

    def has_object_permission(self, request, view, obj):
        """Allow reading for everyone, writing only for the owner."""
        return request.method in SAFE_METHODS or obj.pk == request.user.pk
