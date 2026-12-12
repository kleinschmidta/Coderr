from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import CustomUser
from .permissions import IsProfileOwnerOrReadOnly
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


class ProfileView(RetrieveUpdateAPIView):
    """Show any user profile; only the owner may update it."""

    queryset = CustomUser.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated, IsProfileOwnerOrReadOnly]
    http_method_names = ["get", "patch", "options"]


class ProfileListView(ListAPIView):
    """Base view listing all profiles of one user type."""

    permission_classes = [IsAuthenticated]
    pagination_class = None
    user_type = None
    serializer_class = ProfileSerializer

    def get_queryset(self):
        """Return all users of user_type ordered by id."""
        return CustomUser.objects.filter(type=self.user_type).order_by("id")


class BusinessProfilesView(ProfileListView):
    """List all business profiles."""

    user_type = CustomUser.UserType.BUSINESS
    serializer_class = BusinessProfileSerializer


class CustomerProfilesView(ProfileListView):
    """List all customer profiles."""

    user_type = CustomUser.UserType.CUSTOMER
    serializer_class = CustomerProfileSerializer
