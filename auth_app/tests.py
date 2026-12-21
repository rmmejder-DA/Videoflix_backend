from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.utils import build_token, build_uid

User = get_user_model()


class AuthTestCase(TestCase):
    """Shared helpers for creating users and clients."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='user@example.com', email='user@example.com', password='Str0ng-Pass!', is_active=True,
        )

    def login_cookies(self):
        """Store valid JWT cookies on the test client."""
        refresh = RefreshToken.for_user(self.user)
        self.client.cookies['access_token'] = str(refresh.access_token)
        self.client.cookies['refresh_token'] = str(refresh)


class RegisterTests(AuthTestCase):
    """Tests for account registration."""

    def test_register_creates_inactive_user_and_queues_email(self):
        data = {'email': 'new@example.com', 'password': 'Str0ng-Pass!', 'confirmed_password': 'Str0ng-Pass!'}
        with patch('auth_app.api.views.enqueue') as enqueue:
            response = self.client.post(reverse('register'), data, format='json')
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email='new@example.com')
        self.assertFalse(user.is_active)
        self.assertEqual(response.data['user'], {'id': user.pk, 'email': 'new@example.com'})
        enqueue.assert_called_once()

    def test_register_rejects_mismatched_passwords(self):
        data = {'email': 'new@example.com', 'password': 'Str0ng-Pass!', 'confirmed_password': 'other'}
        response = self.client.post(reverse('register'), data, format='json')
        self.assertEqual(response.status_code, 400)


class ActivationAndLoginTests(AuthTestCase):
    """Tests for activation, login, logout and token refresh."""

    def test_activate_with_valid_token_enables_account(self):
        inactive = User.objects.create_user(username='x@example.com', email='x@example.com', password='Str0ng-Pass!')
        url = reverse('activate', args=[build_uid(inactive), build_token(inactive)])
        response = self.client.get(url)
        inactive.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(inactive.is_active)

    def test_activate_with_invalid_token_fails(self):
        url = reverse('activate', args=[build_uid(self.user), 'invalid-token'])
        self.assertEqual(self.client.get(url).status_code, 400)

    def test_login_sets_http_only_cookies(self):
        data = {'email': 'user@example.com', 'password': 'Str0ng-Pass!'}
        response = self.client.post(reverse('login'), data, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cookies['access_token']['httponly'])
        self.assertTrue(response.cookies['refresh_token']['httponly'])

    def test_login_rejects_inactive_account_with_clear_message(self):
        User.objects.create_user(username='x@example.com', email='x@example.com', password='Str0ng-Pass!', is_active=False)
        response = self.client.post(reverse('login'), {'email': 'x@example.com', 'password': 'Str0ng-Pass!'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('not activated', str(response.data))

    def test_login_rejects_wrong_password(self):
        data = {'email': 'user@example.com', 'password': 'wrong'}
        self.assertEqual(self.client.post(reverse('login'), data, format='json').status_code, 400)

    def test_logout_without_refresh_cookie_returns_400(self):
        self.assertEqual(self.client.post(reverse('logout')).status_code, 400)

    def test_logout_blacklists_refresh_token(self):
        self.login_cookies()
        old_refresh = self.client.cookies['refresh_token'].value
        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, 200)
        self.client.cookies['refresh_token'] = old_refresh
        refresh = self.client.post(reverse('token_refresh'))
        self.assertEqual(refresh.status_code, 401)

    def test_activation_and_reset_emails_are_sent(self):
        from django.core import mail
        from auth_app.tasks import send_activation_email, send_password_reset_email
        send_activation_email(self.user.pk)
        send_password_reset_email(self.user.pk)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('activate', mail.outbox[0].alternatives[0][0])
        self.assertIn('confirm_password', mail.outbox[1].alternatives[0][0])

    def test_token_refresh_issues_new_access_cookie(self):
        self.login_cookies()
        response = self.client.post(reverse('token_refresh'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('access_token', response.cookies)

    def test_token_refresh_without_cookie_returns_400(self):
        self.assertEqual(self.client.post(reverse('token_refresh')).status_code, 400)


class PasswordResetTests(AuthTestCase):
    """Tests for the password reset flow."""

    def test_reset_request_returns_200_for_unknown_email(self):
        with patch('auth_app.api.views.enqueue') as enqueue:
            response = self.client.post(reverse('password_reset'), {'email': 'nobody@example.com'}, format='json')
        self.assertEqual(response.status_code, 200)
        enqueue.assert_not_called()

    def test_confirm_rejects_mismatched_passwords(self):
        url = reverse('password_confirm', args=[build_uid(self.user), build_token(self.user)])
        data = {'new_password': 'N3w-Secret!', 'confirm_password': 'different'}
        self.assertEqual(self.client.post(url, data, format='json').status_code, 400)

    def test_confirm_sets_new_password(self):
        url = reverse('password_confirm', args=[build_uid(self.user), build_token(self.user)])
        data = {'new_password': 'N3w-Secret!', 'confirm_password': 'N3w-Secret!'}
        self.assertEqual(self.client.post(url, data, format='json').status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('N3w-Secret!'))


class CookieAuthenticationTests(AuthTestCase):
    """The video list accepts the access_token cookie only."""

    def test_video_list_requires_authentication(self):
        self.assertEqual(self.client.get(reverse('video_list')).status_code, 401)

    def test_video_list_accepts_access_cookie(self):
        self.login_cookies()
        self.assertEqual(self.client.get(reverse('video_list')).status_code, 200)
