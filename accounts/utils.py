"""Small helpers so every app reads a user's role the same way.

Roles come from Student 1's `events.UserProfile.role` ("student" / "organizer").
Superusers are treated as admins even if they have no profile.
"""
from events.models import UserProfile

ROLE_ADMIN = 'admin'


def get_role(user):
    """Return 'admin', 'organizer', 'student', or None (anonymous / no profile)."""
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return ROLE_ADMIN
    profile = getattr(user, 'profile', None)  # reverse OneToOne; missing profile -> None
    return profile.role if profile else None


def is_student(user):
    return get_role(user) == UserProfile.ROLE_STUDENT


def is_organizer(user):
    return get_role(user) in (UserProfile.ROLE_ORGANIZER, ROLE_ADMIN)


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
def get_client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_event(request, event, user=None, detail=''):
    """Write one row to the audit log. Never raises, so logging can't break a request."""
    from .models import AuditLog

    try:
        if user is None and request is not None and request.user.is_authenticated:
            user = request.user
        AuditLog.objects.create(user=user, event=event, detail=detail[:255], ip_address=get_client_ip(request))
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# Emails: verification + password reset (console backend in development)
# ---------------------------------------------------------------------------
from django.conf import settings  # noqa: E402
from django.contrib.auth.tokens import default_token_generator  # noqa: E402
from django.core.mail import send_mail  # noqa: E402
from django.utils.encoding import force_bytes, force_str  # noqa: E402
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode  # noqa: E402


def make_uid_and_token(user):
    return urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)


def user_from_uid_and_token(uid, token):
    """Return the user if uid/token are valid, else None."""
    from django.contrib.auth.models import User

    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None
    return user if default_token_generator.check_token(user, token) else None


def send_verification_email(user):
    uid, token = make_uid_and_token(user)
    link = f'{settings.SITE_URL}/api/auth/verify-email/{uid}/{token}/'
    send_mail(
        subject='Verify your CIS Events account',
        message=(
            f'Hi {user.first_name or user.username},\n\n'
            f'Please confirm your email address to activate your account:\n{link}\n\n'
            'If you did not sign up, you can ignore this email.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_password_reset_email(user):
    uid, token = make_uid_and_token(user)
    link = f'{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}'
    send_mail(
        subject='Reset your CIS Events password',
        message=(
            f'Hi {user.first_name or user.username},\n\n'
            f'Use this link to choose a new password:\n{link}\n\n'
            f'(uid: {uid}  token: {token})\n\n'
            'If you did not ask for this, you can ignore this email.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
