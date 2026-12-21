from django.conf import settings
from django.db import models


class OrganizerRequest(models.Model):
    """A student asks to become an organizer; an admin approves or rejects it.

    Nobody can pick the organizer role during signup. This is the only way to get it
    (besides an admin editing the profile in the Django admin).
    """

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='organizer_requests')
    society_name = models.CharField(max_length=120)
    reason = models.TextField(max_length=500)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_organizer_requests'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            # a user can only have one open (pending) request at a time
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(status='pending'),
                name='one_pending_organizer_request_per_user',
            ),
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.society_name} ({self.status})'

    def approve(self, admin_user):
        """Give the user the organizer role and close the request."""
        from django.utils import timezone

        from events.models import UserProfile

        profile, _ = UserProfile.objects.get_or_create(
            user=self.user, defaults={'role': UserProfile.ROLE_ORGANIZER}
        )
        profile.role = UserProfile.ROLE_ORGANIZER
        profile.save(update_fields=['role'])
        self.status = self.STATUS_APPROVED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
        AuditLog.objects.create(
            user=self.user, event='role_changed',
            detail=f'Approved as organizer for {self.society_name} by {admin_user.username}',
        )

    def reject(self, admin_user):
        from django.utils import timezone

        self.status = self.STATUS_REJECTED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
        AuditLog.objects.create(
            user=self.user, event='role_changed',
            detail=f'Organizer request for {self.society_name} rejected by {admin_user.username}',
        )


class AuditLog(models.Model):
    """Security history: who did what, when, and from where. Read-only for admins."""

    EVENT_CHOICES = [
        ('register', 'Registered'),
        ('email_verified', 'Email verified'),
        ('login_success', 'Login success'),
        ('login_failed', 'Login failed'),
        ('logout', 'Logout'),
        ('password_changed', 'Password changed'),
        ('password_reset_requested', 'Password reset requested'),
        ('password_reset', 'Password reset completed'),
        ('organizer_requested', 'Organizer role requested'),
        ('role_changed', 'Role changed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs'
    )
    event = models.CharField(max_length=30, choices=EVENT_CHOICES)
    detail = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        who = self.user.username if self.user else 'anonymous'
        return f'{self.created_at:%Y-%m-%d %H:%M} {who}: {self.event}'
