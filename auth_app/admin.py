from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


PROFILE_FIELDS = (
    "type",
    "location",
    "tel",
    "description",
    "working_hours",
    "file",
    "uploaded_at",
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Admin for users, extended by the Coderr profile fields."""

    list_display = ("id", "username", "email", "type", "is_staff")
    list_filter = ("type", "is_staff", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("Profile", {"fields": PROFILE_FIELDS}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Profile", {"fields": ("email", "type")}),
    )
