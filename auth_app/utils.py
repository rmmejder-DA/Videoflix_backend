"""Helpers for activation links, password reset links and auth cookies."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

ACTIVATION_PATH = 'pages/auth/activate.html'
PASSWORD_RESET_PATH = 'pages/auth/confirm_password.html'


def build_uid(user):
    """Return the base64 encoded primary key of the user."""
    return urlsafe_base64_encode(force_bytes(user.pk))


def build_token(user):
    """Return a one-time token for the user."""
    return default_token_generator.make_token(user)


def get_user_from_uid(uidb64):
    """Return the user matching the base64 encoded uid or None."""
    user_model = get_user_model()
    try:
        pk = force_str(urlsafe_base64_decode(uidb64))
        return user_model.objects.get(pk=pk)
    except (TypeError, ValueError, OverflowError, user_model.DoesNotExist):
        return None


def is_valid_token(user, token):
    """Check whether the token belongs to the user and is not expired or used."""
    return default_token_generator.check_token(user, token)


def build_frontend_link(path, user):
    """Return the frontend URL that carries uid and token as query parameters."""
    uid = build_uid(user)
    token = build_token(user)
    return f"{settings.FRONTEND_URL}/{path}?uid={uid}&token={token}"


def auth_cookie_max_age(lifetime_name):
    """Return the lifetime of a JWT setting in seconds."""
    return int(settings.SIMPLE_JWT[lifetime_name].total_seconds())


def set_auth_cookies(response, access_token, refresh_token=None):
    """Store the JWT tokens in HttpOnly cookies on the response."""
    cookie_options = {
        'httponly': True,
        'secure': settings.AUTH_COOKIE_SECURE,
        'samesite': settings.AUTH_COOKIE_SAMESITE,
    }
    response.set_cookie(
        'access_token', access_token,
        max_age=auth_cookie_max_age('ACCESS_TOKEN_LIFETIME'), **cookie_options,
    )
    if refresh_token is not None:
        response.set_cookie(
            'refresh_token', refresh_token,
            max_age=auth_cookie_max_age('REFRESH_TOKEN_LIFETIME'), **cookie_options,
        )
    return response


def delete_auth_cookies(response):
    """Remove the JWT cookies from the client."""
    response.delete_cookie('access_token')
    response.delete_cookie('refresh_token')
    return response
