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
