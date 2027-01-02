import csv
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from events.models import Event, Registration, ScheduleItem, Speaker, TeamFee, TeamMember
from .forms import EventForm
from .extras import read_schedule, read_speakers, save_speakers_and_schedule
from .permissions import organizer_required
from .services import cancel_registration, register_for_event
from django.contrib import messages
from datetime import timedelta
from django.db import transaction

def event_list(request):
    events = Event.objects.filter(status="upcoming", start_datetime__gt=timezone.now())
    lines = [f"{e.id}: {e.title} - {e.seats_left()} seats left" for e in events]
    return HttpResponse("\n".join(lines) or "No upcoming events", content_type="text/plain")

@login_required
@require_http_methods(["GET", "POST"])
def register(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        try:
            register_for_event(request.user, event, request.POST, request.FILES)
        except ValidationError as e:
            for text in e.messages:
                messages.error(request, text)
        else:
            messages.success(request, "You are registered for " + event.title + ".")
            return redirect("event_detail", event_id=event.id)
    profile = getattr(request.user, "profile", None)
    prefill = {
        "name": request.user.get_full_name() or request.user.username,
        "email": request.user.email,
        "phone": profile.phone if profile else "",
    }
    member_range = range(1, (event.team_max_size if event.allow_teams else 1) + 1)
    return render(request, "registration/register.html", {
        "event": event,
        "form": request.POST if request.method == "POST" else {},
        "team_sizes": range(event.team_min_size, event.team_max_size + 1),
        "member_range": member_range,
        "prefill": prefill,
    })


@login_required
@require_POST
def cancel(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    try:
        cancel_registration(request.user, event)
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
    else:
        messages.success(request, "Registration cancelled for " + event.title + ".")
    return redirect("event_detail", event_id=event.id)

@organizer_required
@require_http_methods(["GET", "POST"])
def create_event(request):
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        form_ok = form.is_valid()
        category = form.cleaned_data.get("category") if form_ok else request.POST.get("category", "")
        speakers, speaker_errors = read_speakers(request.POST, request.FILES, category)
        schedule, schedule_errors = read_schedule(request.POST)
        problems = speaker_errors + schedule_errors
        if form_ok and not problems:
            with transaction.atomic():
                event = form.save(commit=False)
                event.organizer = request.user
                event.save()
                form.sync_team_fees(event)
                save_speakers_and_schedule(event, speakers, schedule)
            messages.success(request, "Event created: " + event.title)
            return redirect("organizer_events")
        for text in problems:
            messages.error(request, text)
        return render(request, "registration/event_form.html", {"form": form, "mode": "Create", "nav_active": "create"}, status=400)
    return render(request, "registration/event_form.html", {"form": EventForm(), "mode": "Create", "nav_active": "create"})


@organizer_required
@require_http_methods(["GET", "POST"])
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only edit your own events.", status=403, content_type="text/plain")
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES, instance=event)
        form_ok = form.is_valid()
        category = form.cleaned_data.get("category") if form_ok else request.POST.get("category", "")
        speakers, speaker_errors = read_speakers(request.POST, request.FILES, category)
        schedule, schedule_errors = read_schedule(request.POST)
        problems = speaker_errors + schedule_errors
        if form_ok and not problems:
            with transaction.atomic():
                form.save()
                save_speakers_and_schedule(event, speakers, schedule)
            messages.success(request, "Event updated: " + event.title)
            return redirect("organizer_events")
        for text in problems:
            messages.error(request, text)
        return render(request, "registration/event_form.html", {"form": form, "mode": "Edit", "nav_active": "events"}, status=400)
    return render(request, "registration/event_form.html", {"form": EventForm(instance=event), "mode": "Edit", "nav_active": "events"})

@organizer_required
@require_POST
def cancel_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only cancel your own events.", status=403, content_type="text/plain")
    if event.status == Event.STATUS_CANCELLED:
        messages.error(request, "Event is already cancelled.")
    elif event.status == Event.STATUS_COMPLETED:
        messages.error(request, "A completed event can't be cancelled.")
    else:
        event.status = Event.STATUS_CANCELLED
        event.save()
        messages.success(request, "Event cancelled: " + event.title)
    return redirect("organizer_events")


@organizer_required
@require_POST
def delete_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only delete your own events.", status=403, content_type="text/plain")
    title = event.title
    event.delete()
    messages.success(request, "Event deleted: " + title)
    return redirect("organizer_events")
def _not_your_event(request, event):
    return event.organizer_id != request.user.id






@organizer_required
@require_GET
def participants(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only see your own events' participants.", status=403, content_type="text/plain")
    people = [
        {
            "username": r.student.username,
            "name": r.student.get_full_name(),
            "email": r.student.email,
            "registered_at": r.registered_at.isoformat(),            
            "registration_id": r.id,
            "team_name": r.team_name,
            "team_size": r.team_size,
            "total_fee": r.total_fee,
            "payment_status": r.payment_status,
            "transaction_id": r.transaction_id,
            "payment_proof_url": r.payment_proof.url if r.payment_proof else "",
        }
        for r in event.registrations.select_related("student")
    ]
    return JsonResponse({"event": event.title, "count": len(people), "participants": people})

@organizer_required
@require_GET
def organizer_dashboard(request):
    events = list(Event.objects.filter(organizer=request.user).prefetch_related("registrations"))
    upcoming = [e for e in events if e.status == Event.STATUS_UPCOMING]
    competitions = [e for e in events if e.is_competition]
    total_regs = sum(e.registered_count() for e in events)
    recent_regs = (
        Registration.objects.filter(event__organizer=request.user)
        .select_related("event", "student")
        .order_by("-registered_at")[:10]
    )
    calendar_data = [
        {
            "date": timezone.localtime(e.start_datetime).strftime("%Y-%m-%d"),
            "title": e.title,
            "type": e.type,
            "url": f"/events/{e.id}/",
        }
        for e in events
    ]
    almost_full = [e for e in events if e.almost_full or e.is_full()]
    closing_soon = [e for e in events if e.closing_soon]
    return render(
        request,
        "registration/organizer_dashboard.html",
        {
            "nav_active": "dashboard",
            "total_events": len(events),
            "total_competitions": len(competitions),
            "upcoming_count": len(upcoming),
            "total_registrations": total_regs,
            "upcoming_events": upcoming,
            "recent_registrations": recent_regs,
            "calendar_data": calendar_data,
            "today_iso": timezone.localdate().isoformat(),
            "almost_full_events": almost_full,
            "closing_soon_events": closing_soon,
        },
    )


@organizer_required
@require_GET
def organizer_events(request):
    events = Event.objects.filter(organizer=request.user)
    return render(
        request,
        "registration/organizer_events.html",
        {"events": events, "nav_active": "events", "initial_type": ""},
    )


@organizer_required
@require_GET
def organizer_competitions(request):
    events = Event.objects.filter(organizer=request.user)
    return render(
        request,
        "registration/organizer_events.html",
        {"events": events, "nav_active": "competitions", "initial_type": "Competition"},
    )


@organizer_required
@require_GET
def organizer_participants(request, event_id=None):
    all_events = list(Event.objects.filter(organizer=request.user))
    selected = None
    if event_id is not None:
        selected = get_object_or_404(Event, id=event_id)
        if _not_your_event(request, selected):
            return HttpResponse("You can only see your own events' participants.", status=403, content_type="text/plain")
    elif all_events:
        selected = all_events[0]

    regs = []
    verified_count = 0
    pending_count = 0
    if selected:
        regs = list(
            selected.registrations.select_related("student")
            .prefetch_related("members")
            .order_by("-registered_at")
        )
        verified_count = sum(1 for r in regs if r.payment_status == "verified")
        pending_count = sum(1 for r in regs if r.payment_status == "pending")

    return render(
        request,
        "registration/organizer_participants.html",
        {
            "nav_active": "participants",
            "all_events": all_events,
            "selected_event": selected,
            "registrations": regs,
            "verified_count": verified_count,
            "pending_count": pending_count,
        },
    )


@require_GET
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    is_registered = (
        request.user.is_authenticated
        and event.registrations.filter(student=request.user).exists()
    )
    return render(request, "registration/event_detail.html",
                  {"event": event, "is_registered": is_registered})


@login_required
@require_GET
def my_registrations(request):
    registrations = Registration.objects.filter(student=request.user).select_related("event")
    return render(request, "registration/my_registrations.html", {"registrations": registrations})

@organizer_required
@require_POST
def registration_review(request, registration_id):
    reg = get_object_or_404(Registration.objects.select_related("event", "student"), id=registration_id)
    if _not_your_event(request, reg.event):
        return HttpResponse("You can only review payments for your own events.", status=403, content_type="text/plain")
    action = request.POST.get("action")
    if action not in ("verify", "reject"):
        messages.error(request, "Choose verify or reject.")
    elif reg.payment_status == "free":
        messages.error(request, "This registration is free, so there is no payment to review.")
    else:
        reg.payment_status = "verified" if action == "verify" else "rejected"
        reg.save(update_fields=["payment_status"])
        messages.success(request, "Payment " + reg.payment_status + " for " + reg.student.username + ".")
    return redirect("organizer_events")

def _csv_safe(value):
    # stop Excel from running a name like "=SUM(...)" as a formula
    value = "" if value is None else str(value)
    if value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


@organizer_required
@require_GET
def participants_export(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only export your own events' participants.", status=403, content_type="text/plain")
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="event-' + str(event.id) + '-participants.csv"'
    response["Cache-Control"] = "no-store"
    writer = csv.writer(response)
    writer.writerow([
        "Registration ID", "Username", "Team name", "Team size", "Role", "Name", "Phone", "CNIC", "Email",
        "Total fee", "Payment status", "Transaction ID", "Registered at",
    ])
    members = (
        TeamMember.objects.filter(registration__event=event)
        .select_related("registration", "registration__student")
        .order_by("registration__registered_at", "registration_id", "-is_leader", "id")
    )
    for m in members:
        r = m.registration
        writer.writerow([_csv_safe(v) for v in [
            r.id, r.student.username, r.team_name, r.team_size,
            "Leader" if m.is_leader else "Member",
            m.name, m.phone, m.cnic, m.email,
            r.total_fee, r.payment_status, r.transaction_id,
            r.registered_at.strftime("%Y-%m-%d %H:%M"),
        ]])
    return response

@organizer_required
@require_POST
def duplicate_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if _not_your_event(request, event):
        return HttpResponse("You can only duplicate your own events.", status=403, content_type="text/plain")

    # if the old dates are in the past, move the copy forward in whole weeks
    shift = timedelta(0)
    now = timezone.now()
    if event.start_datetime <= now:
        weeks = (now - event.start_datetime).days // 7 + 1
        shift = timedelta(weeks=weeks)

    with transaction.atomic():
        copy = Event.objects.get(pk=event.pk)
        copy.pk = None
        copy.id = None
        copy.title = "Copy of " + event.title
        copy.status = Event.STATUS_UPCOMING
        copy.start_datetime = event.start_datetime + shift
        copy.end_datetime = event.end_datetime + shift
        if event.registration_deadline:
            copy.registration_deadline = event.registration_deadline + shift
        copy.save()
        TeamFee.objects.bulk_create([
            TeamFee(event=copy, size=t.size, amount=t.amount) for t in event.team_fees.all()
        ])
        Speaker.objects.bulk_create([
            Speaker(event=copy, name=x.name, title=x.title, bio=x.bio, photo=x.photo) for x in event.speakers.all()
        ])
        ScheduleItem.objects.bulk_create([
            ScheduleItem(event=copy, start=x.start, end=x.end, title=x.title, description=x.description)
            for x in event.schedule.all()
        ])
    messages.success(request, "Event duplicated. Check the dates and details before sharing it.")
    return redirect("edit_event", event_id=copy.id)