from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import CustomUser
from .serializers import (
    BusinessProfileSerializer,
    CustomerProfileSerializer,
    ProfileSerializer,
    RegistrationSerializer,
)


def auth_response(user, status_code):
    """Return the token response shared by registration and login."""
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {
            "token": token.key,
            "username": user.username,
            "email": user.email,
            "user_id": user.id,
        },
        status=status_code,
    )


class RegistrationView(APIView):
    """Register a customer or business user and return a token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Create the user and respond with token and user data."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return auth_response(user, status.HTTP_201_CREATED)


class LoginView(APIView):
    """Log a user in with username and password and return a token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Return the token response or 400 for invalid credentials."""
        user = self.authenticate_user(request)
        if user is None:
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return auth_response(user, status.HTTP_200_OK)

    def authenticate_user(self, request):
        """Return the user, or None if credentials are missing or wrong."""
        username = request.data.get("username")
        password = request.data.get("password")
        if not username or not password:
            return None
        return authenticate(request, username=username, password=password)


class ProfileView(APIView):
    """Show any user profile; only the owner may update it."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """Return the profile of the given user or 404."""
        user = get_object_or_404(CustomUser, pk=pk)
        return Response(ProfileSerializer(user).data)

    def patch(self, request, pk):
        """Partially update the own profile; others get 403."""
        if request.user.pk != pk:
            return Response(status=status.HTTP_403_FORBIDDEN)

        user = get_object_or_404(CustomUser, pk=pk)
        serializer = ProfileSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ProfileListView(APIView):
    """Base view listing all profiles of one user type."""

    permission_classes = [IsAuthenticated]
    user_type = None
    serializer_class = ProfileSerializer

    def get(self, request):
        """Return all users of user_type ordered by id."""
        users = CustomUser.objects.filter(type=self.user_type).order_by("id")
        return Response(self.serializer_class(users, many=True).data)


class BusinessProfilesView(ProfileListView):
    """List all business profiles."""

    user_type = CustomUser.UserType.BUSINESS
    serializer_class = BusinessProfileSerializer


class CustomerProfilesView(ProfileListView):
    """List all customer profiles."""

    user_type = CustomUser.UserType.CUSTOMER
    serializer_class = CustomerProfileSerializer
