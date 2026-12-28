# Fields the organizer templates need (for Student 1 and Student 3)

The templates read these names. Add them to `models.py` (or keep the same names on whatever
you build) and the dev sample data can be deleted. Existing fields (title, venue, capacity,
status, organizer, start_datetime, end_datetime, description) stay as they are.

## Event — new fields

```python
class Event(models.Model):
    TYPE_CHOICES = [("Event", "Event"), ("Competition", "Competition")]
    CATEGORY_CHOICES = [
        ("Bootcamp", "Bootcamp"), ("Workshop", "Workshop"),
        ("Conference", "Conference"), ("Seminar", "Seminar"),            # type = Event
        ("Hackathon", "Hackathon"), ("Coding Competition", "Coding Competition"),  # type = Competition
    ]
    type = models.CharField(max_length=12, choices=TYPE_CHOICES, default="Event")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    short_description = models.CharField(max_length=160, blank=True)
    card_image = models.ImageField(upload_to="events/cards/", blank=True)      # needs Pillow
    banner_image = models.ImageField(upload_to="events/banners/", blank=True)
    registration_deadline = models.DateTimeField()

    # --- participation (competitions only; plain events are individual-only) ---
    allow_individual = models.BooleanField(default=True)
    allow_teams = models.BooleanField(default=False)
    team_min_size = models.PositiveSmallIntegerField(default=2)   # used when allow_teams
    team_max_size = models.PositiveSmallIntegerField(default=4)   # used when allow_teams (max 10)

    # --- fee (every type) ---
    is_paid = models.BooleanField(default=False)
    fee_amount = models.PositiveIntegerField(default=0)        # PKR, plain events only
    individual_fee = models.PositiveIntegerField(default=0)    # PKR, competitions that allow individuals
    # team fees live in TeamFee (one row per team size). Old fields accept_teams and fee_per are removed.
    payment_method = models.CharField(max_length=30, blank=True)   # Bank transfer / JazzCash / Easypaisa
    account_title = models.CharField(max_length=120, blank=True)
    account_number = models.CharField(max_length=60, blank=True)   # account no. or IBAN
    bank_name = models.CharField(max_length=80, blank=True)
    payment_instructions = models.TextField(blank=True)

    # helpers the templates call (properties or methods without arguments)
    #   registered_count / seats_left / percent_full / is_full / almost_full
    #   closing_soon / deadline_label / fee_label / is_competition / has_speakers
    #   fee_options / team_fee_for(size)
    #   get_status_display()
    #
    #   fee_options -> list of {"label", "amount"}, e.g.
    #       [{"label": "Individual", "amount": 500}, {"label": "Team of 2", "amount": 1000}, ...]
    #       (plain events: one item with fee_amount; free events: empty list)
    #   fee_label   -> "Free", "PKR 500" or "From PKR 500" when there are several options
    #   team_fee_for(size) -> the TeamFee.amount for that size (raise if the size is not allowed)
```

Fees for a **free** event are ignored, but `allow_individual`, `allow_teams` and the team sizes still apply.

The templates call `event.registered` — in the real model make it a property that returns
`self.registrations.count()` (or rename it in the templates with find-and-replace).

## TeamFee — new, one row per team size (competitions that allow teams)

```python
class TeamFee(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="team_fees")
    size = models.PositiveSmallIntegerField()                # from team_min_size to team_max_size
    amount = models.PositiveIntegerField()                   # PKR, TOTAL for the whole team (not per person)

    class Meta:
        unique_together = [("event", "size")]
        ordering = ["size"]
```

Example for "Teams of 2 to 4": `(2, 1000)`, `(3, 1400)`, `(4, 1800)`. When the organizer changes
min or max, create the missing rows and delete the rows outside the range.

The organizer form posts: `allow_individual`, `allow_teams`, `team_min`, `team_max`,
`individual_fee`, and `team_fee_<size>` (`team_fee_2`, `team_fee_3`, ...). Validation (the same
checks run in `manage.js`):
* at least one of individual or team is allowed;
* if teams: `team_min >= 2`, `team_max >= team_min`, `team_max <= 10`;
* if paid: every visible fee amount is greater than 0 (`individual_fee` when individuals are
  allowed, every `team_fee_<size>` when teams are allowed; `fee_amount` for plain events).

## Speaker — only for category Seminar or Conference

```python
class Speaker(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="speakers")
    name = models.CharField(max_length=120)
    title = models.CharField(max_length=160, blank=True)   # designation / organisation
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="events/speakers/", blank=True)
```

The create form posts repeated fields: `speaker_name`, `speaker_title`, `speaker_bio`,
`speaker_photo`. In the view use `request.POST.getlist("speaker_name")` and zip them (see
`_speakers_from_post` in `dev_views.py`). Rule: Seminar/Conference need at least one speaker.

## ScheduleItem — optional

```python
class ScheduleItem(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="schedule")
    start = models.TimeField(); end = models.TimeField(null=True, blank=True)
    title = models.CharField(max_length=120); description = models.CharField(max_length=200, blank=True)
```

Posted as repeated `sch_start`, `sch_end`, `sch_title`, `sch_desc`.

## Registration — new fields for paid events and teams

```python
class Registration(models.Model):
    PAYMENT = [("free", "Free"), ("pending", "Pending"), ("verified", "Verified"), ("rejected", "Rejected")]
    team_name = models.CharField(max_length=80, blank=True)        # empty for individuals
    team_size = models.PositiveSmallIntegerField(default=1)        # 1 for individuals
    total_fee = models.PositiveIntegerField(default=0)             # PKR, copied from the fee at registration time
    payment_status = models.CharField(max_length=10, choices=PAYMENT, default="free")
    payment_proof = models.ImageField(upload_to="payments/", blank=True)   # screenshot from the student
    transaction_id = models.CharField(max_length=60, blank=True)

    # helpers the templates call: members (related name below), leader (the member with is_leader=True)
```

## TeamMember — new, every participant's details

```python
class TeamMember(models.Model):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name="members")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=12)       # 03XX-XXXXXXX
    cnic = models.CharField(max_length=15)        # 12345-1234567-1  (SENSITIVE)
    email = models.EmailField()
    is_leader = models.BooleanField(default=False)   # exactly one per registration (Member 1)
```

Individuals have one member, the leader. The registration form posts per member:
`member_<n>_name`, `member_<n>_phone`, `member_<n>_cnic`, `member_<n>_email` (n = 1..team size),
plus `format` (`individual` or `team`), `team_name`, `team_size`, `transaction_id`, `payment_screenshot`.

Rules for the registration view (Student 3):
* free event  → `payment_status = "free"`, no screenshot needed;
* paid event  → screenshot (+ transaction id) required, `payment_status = "pending"`;
* the chosen format (individual or team) must be allowed by `allow_individual` / `allow_teams`;
* team size must be within `team_min_size` and `team_max_size`; teams need a team name;
* create one `TeamMember` per member (Member 1 is the leader); name, phone, CNIC and email are required for each;
* CNIC must be unique per event (also inside one team): reject a CNIC already registered for the same event;
* `total_fee` comes from the `TeamFee` row for the chosen size (teams) or `individual_fee` / `fee_amount`
  (individuals / plain events). Never trust an amount posted by the browser;
* block registration after `registration_deadline`, when full, cancelled or completed
  (extend `Registration.clean()`);
* organizer review: `registration_review` sets `verified` or `rejected`.

## CNIC is sensitive

Organizers only. Show it masked in tables (`*****-*******-3`) and in full only inside the Members
window and the CSV export. Never put it in logs, URLs, query strings or student-facing pages.

## Settings for images

```python
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# urls.py (development):  urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
# forms / templates that upload files: method="post" enctype="multipart/form-data" (already set)
# pip install Pillow
```

## Replacing the dev views (Student 3)

Keep the **context names** and the **URL names**; replace only the data source.

| View (URL name) | Template | Context it needs |
|---|---|---|
| `manage_dashboard` | `manage/dashboard.html` | `stats{total,competitions,upcoming,registrations}`, `agenda`, `feed[{reg,event}]`, `almost_full`, `closing_soon`, `open_count`, `calendar_events` (list of dicts), `today` |
| `manage_events`, `manage_competitions` | `manage/event_list.html` | `events` (all of them), `kind`, `open_id`, `q` |
| `event_create`, `event_edit` | `manage/event_form.html` | `form`, `event` (or None), `speakers`, `schedule`, `event_categories`, `competition_categories`, `speaker_categories` |
| `event_detail` | `manage/event_detail.html` | `event` |
| `manage_participants`, `event_participants` | `manage/participants.html` | `events`, `event` (with `.registrations`; each has `.members`, `.team_name`, `.team_size`, `.total_fee`) |
| `event_register` (`/events/<id>/register/`) | `register.html` | `event` (with `fee_options`, `team_fees`, `team_min_size`, `team_max_size`). Demo page for Student 4; JS in `static/events/js/register.js` |
| `registration_review` (POST) | – | form field `action` = `verify` or `reject` |
| `event_cancel`, `event_delete`, `event_duplicate` (POST) | – | – |
| `participants_export` | – | CSV download, one line per member: team name, member name, phone, CNIC, email, payment status, total fee |

Every view also passes `active`, `page_title`, `me_name`, `me_first`, `me_initials`
(`base_ctx` in `dev_views.py`). Put it in a context processor if you prefer.

`login.html` is a plain form posting `username` and `password` — Student 2 can point it at
Django's `LoginView` with `template_name="events/login.html"`.
