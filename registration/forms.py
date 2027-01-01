from django import forms
from django.utils import timezone

from events.models import Event, TeamFee

EVENT_CATEGORIES = ["Bootcamp", "Workshop", "Conference", "Seminar"]
COMPETITION_CATEGORIES = ["Hackathon", "Coding Competition"]
FEE_FIELDS = ["fee_amount", "individual_fee"]
PAYMENT_TEXT_FIELDS = ["payment_method", "account_title", "account_number", "bank_name", "payment_instructions"]


class EventForm(forms.ModelForm):
    # extra inputs the organizer pages post that are not columns on Event
    fee_mode = forms.ChoiceField(choices=[("free", "Free"), ("paid", "Paid")], required=False)
    team_min = forms.IntegerField(required=False, min_value=2, max_value=10)
    team_max = forms.IntegerField(required=False, min_value=2, max_value=10)

    class Meta:
        model = Event
        fields = [
            "type", "category", "title", "short_description", "description", "venue",
            "capacity", "start_datetime", "end_datetime", "registration_deadline",
            "card_image", "banner_image", "allow_individual", "allow_teams",
            "fee_amount", "individual_fee", "payment_method",
            "account_title", "account_number", "bank_name", "payment_instructions",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.team_fee_values = {}
        self.fields["registration_deadline"].required = True
        for name in FEE_FIELDS:
            self.fields[name].required = False
        if self.instance.pk:
            self.fields["fee_mode"].initial = "paid" if self.instance.is_paid else "free"
            self.fields["team_min"].initial = self.instance.team_min_size
            self.fields["team_max"].initial = self.instance.team_max_size

    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if capacity < 1:
            raise forms.ValidationError("Capacity must be at least 1.")
        return capacity

    def clean_start_datetime(self):
        start = self.cleaned_data["start_datetime"]
        old = self.instance.start_datetime if self.instance.pk else None
        # editing without changing the start time is fine, even if it already started
        if old and old.replace(second=0, microsecond=0) == start.replace(second=0, microsecond=0):
            return start
        if start <= timezone.now():
            raise forms.ValidationError("Start time must be in the future.")
        return start

    def clean(self):
        cd = super().clean()
        self.team_fee_values = {}
        typ, cat = cd.get("type"), cd.get("category")
        is_comp = typ == "Competition"

        # category must match the type
        if typ and cat:
            allowed = COMPETITION_CATEGORIES if is_comp else EVENT_CATEGORIES
            if cat not in allowed:
                self.add_error("category", f"{cat} is not a valid category for this type.")

        # plain events are individual-only
        if not is_comp:
            cd["allow_individual"] = True
            cd["allow_teams"] = False
        elif not cd.get("allow_individual") and not cd.get("allow_teams"):
            self.add_error(None, "Allow individuals, teams, or both.")

        # deadline must be before the event starts
        start, deadline = cd.get("start_datetime"), cd.get("registration_deadline")
        if start and deadline and deadline > start:
            self.add_error("registration_deadline", "Registration deadline must be before the event starts.")

        # team sizes
        tmin, tmax = cd.get("team_min"), cd.get("team_max")
        teams_ok = False
        if cd.get("allow_teams"):
            if tmin is None:
                self.add_error("team_min", "Enter the minimum team size.")
            if tmax is None:
                self.add_error("team_max", "Enter the maximum team size.")
            if tmin is not None and tmax is not None:
                if tmax < tmin:
                    self.add_error("team_max", "Maximum size must be at least the minimum size.")
                else:
                    teams_ok = True

        # fees
        if cd.get("fee_mode") == "paid":
            if not is_comp:
                if not cd.get("fee_amount"):
                    self.add_error("fee_amount", "Enter a fee above 0.")
            else:
                if cd.get("allow_individual") and not cd.get("individual_fee"):
                    self.add_error("individual_fee", "Enter the individual fee (above 0).")
                if teams_ok:
                    for size in range(tmin, tmax + 1):
                        raw = str(self.data.get(f"team_fee_{size}") or "").strip()
                        if raw.isdigit() and int(raw) > 0:
                            self.team_fee_values[size] = int(raw)
                        else:
                            self.add_error(None, f"Enter a fee above 0 for teams of {size}.")
            for name in ("account_title", "account_number", "bank_name"):
                if not (cd.get(name) or "").strip():
                    self.add_error(name, "This field is required for paid activities.")
        else:
            # a free event ignores every fee and payment field
            for name in FEE_FIELDS:
                cd[name] = 0
            for name in PAYMENT_TEXT_FIELDS:
                cd[name] = ""

        for name in FEE_FIELDS:
            if cd.get(name) is None:
                cd[name] = 0
        return cd

    def save(self, commit=True):
        event = super().save(commit=False)
        event.is_paid = self.cleaned_data.get("fee_mode") == "paid"
        if event.allow_teams and self.cleaned_data.get("team_min"):
            event.team_min_size = self.cleaned_data["team_min"]
            event.team_max_size = self.cleaned_data["team_max"]
        if commit:
            event.save()
            self.sync_team_fees(event)
        return event

    def sync_team_fees(self, event):
        """Call after the event is saved: keep one TeamFee row per allowed size."""
        keep = []
        if event.allow_teams and event.is_paid:
            for size, amount in self.team_fee_values.items():
                TeamFee.objects.update_or_create(event=event, size=size, defaults={"amount": amount})
                keep.append(size)
        event.team_fees.exclude(size__in=keep).delete()