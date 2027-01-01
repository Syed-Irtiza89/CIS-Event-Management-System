import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from events.models import Event, Registration, TeamMember, UserProfile

PHONE_RE = re.compile(r"^03\d{2}-\d{7}$")
CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")
MAX_PROOF_BYTES = 2 * 1024 * 1024


def _text(data, key):
    return str(data.get(key) or "").strip()


def _read_members(data, count):
    """Read member_1..member_N from the form data and validate each one.

    Error messages say which member is wrong but never repeat the CNIC.
    """
    errors = []
    members = []
    seen = set()
    for n in range(1, count + 1):
        name = _text(data, f"member_{n}_name")
        phone = _text(data, f"member_{n}_phone")
        if re.match(r"^03\d{9}$", phone):
            phone = f"{phone[:4]}-{phone[4:]}"
        cnic = _text(data, f"member_{n}_cnic")
        email = _text(data, f"member_{n}_email")
        label = f"Member {n}"
        if not name:
            errors.append(f"{label}: name is required.")
        elif len(name) > 120:
            errors.append(f"{label}: name is too long.")
        if not phone:
            errors.append(f"{label}: phone is required.")
        elif not PHONE_RE.match(phone):
            errors.append(f"{label}: phone must look like 03XX-XXXXXXX.")
        if not cnic:
            errors.append(f"{label}: CNIC is required.")
        elif not CNIC_RE.match(cnic):
            errors.append(f"{label}: CNIC must look like XXXXX-XXXXXXX-X.")
        elif cnic in seen:
            errors.append(f"{label}: this CNIC is already used by another member of your team.")
        else:
            seen.add(cnic)
        if not email:
            errors.append(f"{label}: email is required.")
        else:
            try:
                validate_email(email)
            except ValidationError:
                errors.append(f"{label}: enter a valid email.")
        members.append({"name": name, "phone": phone, "cnic": cnic, "email": email})
    return members, errors


def _fee_for(event, fmt, size):
    """The fee always comes from the event, never from the browser."""
    if not event.is_paid:
        return 0
    if fmt == "team":
        return event.team_fee_for(size)
    if event.is_competition:
        return event.individual_fee
    return event.fee_amount


def _check_proof(files):
    proof = files.get("payment_screenshot") if files else None
    if not proof:
        raise ValidationError("Payment screenshot is required for paid events.")
    if proof.size > MAX_PROOF_BYTES:
        raise ValidationError("Payment screenshot must be under 2 MB.")
    try:
        # ImageField checks that it is a real image (uses Pillow)
        forms.ImageField().clean(proof)
    except ValidationError:
        raise ValidationError("Payment screenshot must be a valid image file.")
    return proof


def register_for_event(user, event, data=None, files=None):
    data = data or {}
    files = files or {}

    profile = getattr(user, "profile", None)
    if profile is None or profile.role != UserProfile.ROLE_STUDENT:
        raise ValidationError("Only students can register for events.")

    with transaction.atomic():
        # lock the event row so two students can't take the last seat together
        event = Event.objects.select_for_update().get(pk=event.pk)
        now = timezone.now()

        if event.status in (Event.STATUS_CANCELLED, Event.STATUS_COMPLETED):
            raise ValidationError("Cannot register for a cancelled or completed event.")
        if event.registration_deadline and now > event.registration_deadline:
            raise ValidationError("Registration deadline has passed.")
        if event.start_datetime <= now:
            raise ValidationError("This event has already started.")
        if Registration.objects.filter(event=event, student=user).exists():
            raise ValidationError("You are already registered for this event.")
        if event.is_full():
            raise ValidationError("This event is already full.")

        # individual or team
        fmt = _text(data, "format") or "individual"
        if fmt not in ("individual", "team"):
            raise ValidationError("Choose individual or team registration.")
        if fmt == "individual" and not event.allow_individual:
            raise ValidationError("This event does not allow individual registration.")
        if fmt == "team" and not event.allow_teams:
            raise ValidationError("This event does not allow team registration.")

        team_name = ""
        if fmt == "team":
            try:
                size = int(_text(data, "team_size"))
            except ValueError:
                raise ValidationError("Choose a valid team size.")
            if not (event.team_min_size <= size <= event.team_max_size):
                raise ValidationError(
                    f"Team size must be between {event.team_min_size} and {event.team_max_size}."
                )
            team_name = _text(data, "team_name")
            if not team_name:
                raise ValidationError("Team name is required.")
            if len(team_name) > 80:
                raise ValidationError("Team name is too long (max 80 characters).")
        else:
            size = 1

        members, errors = _read_members(data, size)
        if errors:
            raise ValidationError(errors)

        # CNIC can only be used once per event (members of other registrations)
        taken = TeamMember.objects.filter(
            registration__event=event, cnic__in=[m["cnic"] for m in members if m["cnic"]]
        ).values_list("cnic", flat=True)
        taken = set(taken)
        for n, m in enumerate(members, start=1):
            if m["cnic"] in taken:
                errors.append(f"Member {n}: this CNIC is already registered for this event.")
        if errors:
            raise ValidationError(errors)

        # money
        total_fee = _fee_for(event, fmt, size)
        proof = None
        transaction_id = ""
        if total_fee > 0:
            transaction_id = _text(data, "transaction_id")
            if not transaction_id:
                raise ValidationError("Transaction ID is required for paid events.")
            if len(transaction_id) > 60:
                raise ValidationError("Transaction ID is too long.")
            proof = _check_proof(files)
            payment_status = "pending"
        else:
            payment_status = "free"

        registration = Registration(
            event=event,
            student=user,
            team_name=team_name,
            team_size=size,
            total_fee=total_fee,
            payment_status=payment_status,
            transaction_id=transaction_id,
        )
        if proof is not None:
            registration.payment_proof = proof
        registration.full_clean()
        registration.save()

        # bulk_create skips TeamMember.save(), so this works with or without
        # Student 1's save() fix
        TeamMember.objects.bulk_create([
            TeamMember(registration=registration, is_leader=(i == 0), **m)
            for i, m in enumerate(members)
        ])
    return registration


def cancel_registration(user, event):
    deleted, _ = Registration.objects.filter(event=event, student=user).delete()
    if not deleted:
        raise ValidationError("You are not registered for this event.")