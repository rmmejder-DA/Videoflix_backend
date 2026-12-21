from django.contrib.auth import get_user_model
from django_rq import enqueue
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.api.serializers import (
    EmailSerializer,
    LoginSerializer,
    PasswordConfirmSerializer,
    RegisterSerializer,
)
from auth_app.tasks import send_activation_email, send_password_reset_email
from auth_app.utils import (
    build_token,
    delete_auth_cookies,
    get_user_from_uid,
    is_valid_token,
    set_auth_cookies,
)


class RegisterView(GenericAPIView):
    """Creates an inactive account and sends the activation e-mail."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        enqueue(send_activation_email, user.pk)
        data = {
            'user': {'id': user.pk, 'email': user.email},
            'token': build_token(user),
        }
        return Response(data, status=status.HTTP_201_CREATED)


class ActivateAccountView(GenericAPIView):
    """Activates the account when uid and token are valid."""

    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        user = get_user_from_uid(uidb64)
        if user is None or not is_valid_token(user, token):
            return Response({'detail': 'Activation failed.'}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = True
        user.save(update_fields=['is_active'])
        return Response({'message': 'Account successfully activated.'}, status=status.HTTP_200_OK)


class LoginView(GenericAPIView):
    """Authenticates the user and stores the JWT tokens in HttpOnly cookies."""

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        data = {
            'detail': 'Login successful',
            'user': {'id': user.pk, 'username': user.username},
        }
        response = Response(data, status=status.HTTP_200_OK)
        return set_auth_cookies(response, str(refresh.access_token), str(refresh))


class LogoutView(GenericAPIView):
    """Blacklists the refresh token and deletes the auth cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')
        if not refresh_token:
            return Response({'detail': 'Refresh token missing.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        data = {'detail': 'Logout successful! All tokens will be deleted. Refresh token is now invalid.'}
        return delete_auth_cookies(Response(data, status=status.HTTP_200_OK))


class TokenRefreshView(GenericAPIView):
    """Issues a new access token from the refresh token cookie."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')
        if not refresh_token:
            return Response({'detail': 'Refresh token missing.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            access = str(RefreshToken(refresh_token).access_token)
        except TokenError:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        response = Response({'detail': 'Token refreshed', 'access': access}, status=status.HTTP_200_OK)
        return set_auth_cookies(response, access)


class PasswordResetView(GenericAPIView):
    """Sends a reset link if the e-mail belongs to a user."""

    serializer_class = EmailSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = get_user_model().objects.filter(email__iexact=serializer.validated_data['email']).first()
        if user is not None:
            enqueue(send_password_reset_email, user.pk)
        return Response(
            {'detail': 'An email has been sent to reset your password.'},
            status=status.HTTP_200_OK,
        )


class PasswordConfirmView(GenericAPIView):
    """Sets the new password when uid and token are valid."""

    serializer_class = PasswordConfirmSerializer
    permission_classes = [AllowAny]

    def post(self, request, uidb64, token):
        user = get_user_from_uid(uidb64)
        if user is None or not is_valid_token(user, token):
            return Response({'detail': 'Invalid reset link.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        return Response(
            {'detail': 'Your Password has been successfully reset.'},
            status=status.HTTP_200_OK,
        )
