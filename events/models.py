from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone


# extra details for login users
# Django already has User table for username/password
class UserProfile(models.Model):
    ROLE_STUDENT = "student"
    ROLE_ORGANIZER = "organizer"

    ROLE_CHOICES = [
        (ROLE_STUDENT, "Student"),
        (ROLE_ORGANIZER, "Organizer"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    student_id = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.user.username + " (" + self.role + ")"


class Event(models.Model):
    STATUS_UPCOMING = "upcoming"
    STATUS_ONGOING = "ongoing"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_UPCOMING, "Upcoming"),
        (STATUS_ONGOING, "Ongoing"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    TYPE_CHOICES = [
        ("Event", "Event"),
        ("Competition", "Competition"),
    ]
    CATEGORY_CHOICES = [
        ("Bootcamp", "Bootcamp"),
        ("Workshop", "Workshop"),
        ("Conference", "Conference"),
        ("Seminar", "Seminar"),
        ("Hackathon", "Hackathon"),
        ("Coding Competition", "Coding Competition"),
    ]
    FEE_PER_CHOICES = [
        ("person", "Person"),
        ("team", "Team"),
    ]

    title = models.CharField(max_length=200)
    type = models.CharField(max_length=12, choices=TYPE_CHOICES, default="Event")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="Workshop")
    short_description = models.CharField(max_length=160, blank=True)
    description = models.TextField()
    venue = models.CharField(max_length=200)
    card_image = models.ImageField(upload_to="events/cards/", blank=True)
    banner_image = models.ImageField(upload_to="events/banners/", blank=True)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    registration_deadline = models.DateTimeField(null=True, blank=True)
    # max students allowed for this event
    capacity = models.PositiveIntegerField()
    accept_teams = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_UPCOMING)
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="organized_events")
    created_at = models.DateTimeField(auto_now_add=True)

    # fee (every type)
    is_paid = models.BooleanField(default=False)
    fee_amount = models.PositiveIntegerField(default=0)
    fee_per = models.CharField(max_length=6, choices=FEE_PER_CHOICES, default="person")
    payment_method = models.CharField(max_length=30, blank=True)
    account_title = models.CharField(max_length=120, blank=True)
    account_number = models.CharField(max_length=60, blank=True)
    bank_name = models.CharField(max_length=80, blank=True)
    payment_instructions = models.TextField(blank=True)

    class Meta:
        ordering = ["start_datetime"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(capacity__gte=1),
                name="event_capacity_at_least_1",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def registered(self):
        return self.registrations.count()

    def registered_count(self):
        return self.registrations.count()

    def seats_left(self):
        left = self.capacity - self.registered_count()
        if left < 0:
            return 0
        return left

    def is_full(self):
        if self.registered_count() >= self.capacity:
            return True
        return False

    @property
    def percent_full(self):
        if not self.capacity:
            return 0
        return min(100, int((self.registered_count() / self.capacity) * 100))

    @property
    def almost_full(self):
        return not self.is_full() and self.percent_full >= 80

    @property
    def closing_soon(self):
        if not self.registration_deadline:
            return False
        seconds_left = (self.registration_deadline - timezone.now()).total_seconds()
        return 0 <= seconds_left <= 48 * 3600

    @property
    def deadline_label(self):
        if not self.registration_deadline:
            return ""
        return timezone.localtime(self.registration_deadline).strftime("%b %d, %Y %I:%M %p")

    @property
    def fee_label(self):
        if not self.is_paid:
            return "Free"
        return f"PKR {self.fee_amount} / {self.fee_per}"

    @property
    def is_competition(self):
        return self.type == "Competition"

    @property
    def has_speakers(self):
        return self.speakers.exists()

    def clean(self):
        # end time should be after start time
        if self.start_datetime and self.end_datetime:
            if self.end_datetime <= self.start_datetime:
                raise ValidationError("End time should be after start time.")


class Speaker(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="speakers")
    name = models.CharField(max_length=120)
    title = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="events/speakers/", blank=True)

    def __str__(self):
        return f"{self.name} ({self.event.title})"


class ScheduleItem(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="schedule")
    start = models.TimeField()
    end = models.TimeField(null=True, blank=True)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["start"]

    def __str__(self):
        return f"{self.title} ({self.event.title})"


class Registration(models.Model):
    PAYMENT_CHOICES = [
        ("free", "Free"),
        ("pending", "Pending"),
        ("verified", "Verified"),
        ("rejected", "Rejected"),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="event_registrations")
    team_name = models.CharField(max_length=80, blank=True)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default="free")
    payment_proof = models.ImageField(upload_to="payments/", blank=True)
    transaction_id = models.CharField(max_length=60, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # one student can register only one time for the same event
        constraints = [
            models.UniqueConstraint(
                fields=["event", "student"],
                name="unique_student_event_registration",
            ),
        ]

    def clean(self):
        if self.event:
            if self.event.status in (Event.STATUS_CANCELLED, Event.STATUS_COMPLETED):
                raise ValidationError("Cannot register for a cancelled or completed event.")
            if self.event.registration_deadline and timezone.now() > self.event.registration_deadline:
                raise ValidationError("Registration deadline has passed.")
            if not self.pk and self.event.is_full():
                raise ValidationError("This event is already full.")

    def __str__(self):
        return self.student.username + " -> " + self.event.title

    def clean(self):
        # some checks before saving (also used by admin form)
        if self.event_id is None:
            return

        event = self.event

        if event.status == Event.STATUS_CANCELLED:
            raise ValidationError("This event is cancelled. Registration is not allowed.")

        if event.status == Event.STATUS_COMPLETED:
            raise ValidationError("This event is already completed.")

        # capacity check (skip current row if we are updating it)
        already = event.registrations.count()
        if self.pk:
            already = event.registrations.exclude(pk=self.pk).count()
        if already >= event.capacity:
            raise ValidationError("Event is full. No seats left.")

        # student should have a student profile
        if self.student_id:
            try:
                profile = self.student.profile
            except UserProfile.DoesNotExist:
                raise ValidationError("This user has no profile.")
            else:
                if profile.role != UserProfile.ROLE_STUDENT:
                    raise ValidationError("Only students can register for events.")

    def save(self, *args, **kwargs):
        # run clean() so bad data is not saved from python code
        self.full_clean()
        super().save(*args, **kwargs)
