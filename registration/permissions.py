from functools import wraps
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from events.models import UserProfile


def organizer_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        profile = getattr(request.user, "profile", None)
        if profile is None or profile.role != UserProfile.ROLE_ORGANIZER:
            return HttpResponse("Only organizers can do this.", status=403, content_type="text/plain")
        return view(request, *args, **kwargs)
    return wrapper