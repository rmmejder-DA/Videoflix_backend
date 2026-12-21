"""Background jobs for sending authentication e-mails with Django RQ."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from auth_app.utils import ACTIVATION_PATH, PASSWORD_RESET_PATH, build_frontend_link


def send_activation_email(user_id):
    """Send the account activation link to the user."""
    user = get_user_model().objects.get(pk=user_id)
    link = build_frontend_link(ACTIVATION_PATH, user)
    send_html_email(user, 'Activate your Videoflix account', 'auth_app/activation_email.html', link)


def send_password_reset_email(user_id):
    """Send the password reset link to the user."""
    user = get_user_model().objects.get(pk=user_id)
    link = build_frontend_link(PASSWORD_RESET_PATH, user)
    send_html_email(user, 'Reset your Videoflix password', 'auth_app/password_reset_email.html', link)


def send_html_email(user, subject, template_name, link):
    """Render the template and send it as HTML e-mail with a plain text fallback."""
    context = {'user': user, 'link': link}
    message = EmailMultiAlternatives(
        subject=subject,
        body=f"Open this link to continue: {link}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(render_to_string(template_name, context), 'text/html')
    message.send()
