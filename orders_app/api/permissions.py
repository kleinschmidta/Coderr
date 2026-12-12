from rest_framework.permissions import BasePermission


class IsCustomerUser(BasePermission):
    """Allow access only to authenticated users of type 'customer'."""

    def has_permission(self, request, view):
        """Check that the user is logged in and a customer."""
        user = request.user
        return user.is_authenticated and user.type == "customer"


class IsBusinessUser(BasePermission):
    """Allow access only to authenticated users of type 'business'."""

    def has_permission(self, request, view):
        """Check that the user is logged in and a business user."""
        user = request.user
        return user.is_authenticated and user.type == "business"


class IsStaffUser(BasePermission):
    """Allow access only to authenticated staff (admin) users."""

    def has_permission(self, request, view):
        """Check that the user is logged in and staff."""
        user = request.user
        return user.is_authenticated and user.is_staff


class IsOrderBusinessUser(BasePermission):
    """Allow access only to the business user of the given order."""

    def has_object_permission(self, request, view, obj):
        """Check that the user is the order's business user."""
        return obj.business_user_id == request.user.id
