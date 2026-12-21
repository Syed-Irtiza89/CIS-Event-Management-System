"""Role-based permission classes for DRF views (used by every backend app).

    from accounts.permissions import IsStudent, IsOrganizer, IsEventOrganizerOrAdmin

    class EventCreateView(CreateAPIView):
        permission_classes = [IsOrganizer]

    class EventUpdateView(RetrieveUpdateAPIView):
        permission_classes = [IsOrganizer, IsEventOrganizerOrAdmin]   # only the event's own organizer
"""
from rest_framework.permissions import BasePermission

from .utils import get_role, is_organizer, is_student


class IsStudent(BasePermission):
    message = 'Only students can do this.'

    def has_permission(self, request, view):
        return is_student(request.user)


class IsOrganizer(BasePermission):
    """Organizers (and admins)."""

    message = 'Only organizers can do this.'

    def has_permission(self, request, view):
        return is_organizer(request.user)


class IsAdminRole(BasePermission):
    message = 'Only admins can do this.'

    def has_permission(self, request, view):
        return get_role(request.user) == 'admin'


class IsEventOrganizerOrAdmin(BasePermission):
    """Object-level: an organizer may only touch events they created. Admins may touch any.

    Works on an Event (obj.organizer) or anything with an `event` attribute (e.g. Registration).
    """

    message = 'You can only manage your own events.'

    def has_object_permission(self, request, view, obj):
        if get_role(request.user) == 'admin':
            return True
        event = getattr(obj, 'event', obj)
        return getattr(event, 'organizer_id', None) == request.user.id
