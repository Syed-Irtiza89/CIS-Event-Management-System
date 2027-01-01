from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .models import Event, UserProfile

STUDENT_PAGES = {
    "home": "Home",
    "events": "Events",
    "competitions": "Competitions",
    "detail": "Event Details",
    "register": "Register",
    "success": "Registration Confirmed",
    "registrations": "My Registrations",
    "login": "Student Login",
    "signup": "Student Sign Up",
    "about": "About",
}


def serialize_event(event):
    start_dt = timezone.localtime(event.start_datetime)
    end_dt = timezone.localtime(event.end_datetime)
    deadline_dt = (
        timezone.localtime(event.registration_deadline)
        if event.registration_deadline
        else start_dt
    )
    data = {
        "id": event.id,
        "title": event.title,
        "short": event.short_description or event.description[:120],
        "description": event.description,
        "venue": event.venue,
        "start": start_dt.strftime("%Y-%m-%dT%H:%M"),
        "end": end_dt.strftime("%Y-%m-%dT%H:%M"),
        "deadline": deadline_dt.strftime("%Y-%m-%dT%H:%M"),
        "registered": event.registered_count(),
        "capacity": event.capacity,
        "status": event.get_status_display(),
        "kind": event.type,
        "category": event.category,
        "individual": event.allow_individual,
        "fee": (
            (event.individual_fee if event.is_competition else event.fee_amount)
            if event.is_paid
            else 0
        ),
        "schedule": [
            {
                "id": item.id,
                "title": item.title,
                "start": item.start.strftime("%H:%M"),
                "end": item.end.strftime("%H:%M") if item.end else "",
                "description": item.description,
            }
            for item in event.schedule.all()
        ],
    }
    if event.allow_teams:
        data["team"] = {"min": event.team_min_size, "max": event.team_max_size}
        data["teamFees"] = {str(tf.size): tf.amount for tf in event.team_fees.all()}
    if event.card_image:
        data["image"] = event.card_image.url
    return data


def _live_events_list():
    qs = Event.objects.prefetch_related("schedule", "team_fees", "registrations").all()
    return [serialize_event(e) for e in qs]


def _live_user_payload(user):
    if not user.is_authenticated:
        return None
    profile = getattr(user, "profile", None)
    return {
        "username": user.username,
        "name": user.get_full_name() or user.username,
        "email": user.email,
        "id": profile.student_id if profile else "",
        "department": profile.department if profile else "",
        "phone": profile.phone if profile else "",
        "role": profile.role if profile else "",
    }


@require_GET
def events_api(request):
    return JsonResponse({"events": _live_events_list()})


@require_http_methods(["GET", "POST"])
def student_signup(request):
    if request.user.is_authenticated:
        return redirect("home")

    errors = []
    form_data = {
        "username": "",
        "first_name": "",
        "email": "",
        "student_id": "",
        "department": "",
        "phone": "",
    }

    if request.method == "POST":
        for key in form_data:
            form_data[key] = request.POST.get(key, "").strip()
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")

        if not form_data["username"]:
            errors.append("Username is required.")
        elif User.objects.filter(username__iexact=form_data["username"]).exists():
            errors.append("That username is already taken.")

        if not form_data["email"]:
            errors.append("Email is required.")
        elif User.objects.filter(email__iexact=form_data["email"]).exists():
            errors.append("An account with this email already exists.")

        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        elif password != password2:
            errors.append("Passwords do not match.")

        if not errors:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=form_data["username"],
                    email=form_data["email"],
                    password=password,
                    first_name=form_data["first_name"],
                )
                UserProfile.objects.create(
                    user=user,
                    role=UserProfile.ROLE_STUDENT,
                    student_id=form_data["student_id"],
                    department=form_data["department"],
                    phone=form_data["phone"],
                )
            login(request, user)
            return redirect("home")

    return render(
        request,
        "registration/signup.html",
        {"errors": errors, "form_data": form_data},
    )


@require_GET
def student_page(request, page="home"):
    if page == "login":
        return redirect("login")
    if page == "signup":
        return redirect("student_signup")
    if page == "registrations":
        return redirect("my_registrations")
    if page not in STUDENT_PAGES:
        raise Http404("Unknown page")
    return render(
        request,
        "events/student_app.html",
        {
            "page_key": page,
            "page_title": STUDENT_PAGES[page],
            "live_events": _live_events_list(),
            "live_student": _live_user_payload(request.user),
            "live_registered_ids": (
                list(request.user.event_registrations.values_list("event_id", flat=True))
                if request.user.is_authenticated
                else []
            ),
        },
    )
