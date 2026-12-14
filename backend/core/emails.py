from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import get_connection, send_mail
from django.core.signing import dumps
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from email.utils import formataddr
from .models import DeveloperSettings


def send_momento_mail(subject, message, recipients, force_smtp=False):
    config = DeveloperSettings.current()
    if force_smtp or config.email_enabled:
        if not config.smtp_host or not config.smtp_username or not config.has_smtp_password or not config.outbound_email:
            raise ValueError("Complete the SMTP sender, username, and App Password in Developer settings first.")
        connection = get_connection(
            backend="django.core.mail.backends.smtp.EmailBackend",
            host=config.smtp_host, port=config.smtp_port,
            username=config.smtp_username, password=config.get_smtp_password(),
            use_tls=config.smtp_use_tls, use_ssl=config.smtp_use_ssl, timeout=20,
        )
        sender = formataddr((config.from_name or config.company_name, config.outbound_email))
    else:
        connection = None
        sender = settings.DEFAULT_FROM_EMAIL
    sent = send_mail(subject, message, sender, recipients, fail_silently=False, connection=connection)
    if sent != 1:
        raise OSError("The email provider did not accept the message.")
    return sent


def _frontend_url(request, page, query):
    origin = request.headers.get("Origin", "").rstrip("/")
    base = origin if origin in settings.CORS_ALLOWED_ORIGINS else settings.MOMENTO_FRONTEND_URL.rstrip("/")
    params = "&".join(f"{key}={value}" for key, value in query.items())
    return f"{base}/{page}?{params}"


def send_verification(user, request):
    token = dumps({"user_id": user.pk, "email": user.email}, salt="momento-email-verification")
    url = _frontend_url(request, "verify-email.html", {"token": token})
    send_momento_mail("Verify your Momento email address",
        f"Hello {user.first_name or 'there'},\n\nVerify your email to activate your Momento account:\n{url}\n\nThis link expires in 24 hours. Ignore this message if you did not create the account.", [user.email])

def send_password_reset(user, request):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    url = _frontend_url(request, "password-reset.html", {"uid": uid, "token": token})
    send_momento_mail("Reset your Momento password",
        f"Hello {user.first_name or 'there'},\n\nChoose a new password using this link:\n{url}\n\nIgnore this message if you did not request a reset.", [user.email])
