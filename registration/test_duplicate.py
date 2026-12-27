from datetime import time, timedelta

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from events.models import Event, Registration, ScheduleItem, Speaker, TeamFee, UserProfile


def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user


class DuplicateEventTests(TestCase):
    def setUp(self):
        self.org = make_user("org", "organizer")
        self.org2 = make_user("org2", "organizer")
        self.stu = make_user("stu", "student")
        now = timezone.now()
        self.event = Event.objects.create(
            title="Hack", type="Competition", category="Hackathon", description="d", venue="Hall",
            capacity=20, start_datetime=now + timedelta(days=10), end_datetime=now + timedelta(days=10, hours=3),
            registration_deadline=now + timedelta(days=7), organizer=self.org,
            allow_individual=True, allow_teams=True, team_min_size=2, team_max_size=3,
            is_paid=True, individual_fee=300, account_title="CIS", account_number="1", bank_name="HBL",
        )
        TeamFee.objects.create(event=self.event, size=2, amount=800)
        TeamFee.objects.create(event=self.event, size=3, amount=1100)
        Speaker.objects.create(event=self.event, name="Dr A", title="Prof")
        ScheduleItem.objects.create(event=self.event, start=time(9, 0), title="Opening")
        Registration.objects.create(event=self.event, student=self.stu, total_fee=300, payment_status="pending")
        self.url = reverse("duplicate_event", args=[self.event.id])
        self.client.force_login(self.org)

    def test_copy_is_created_with_details_and_redirects_to_edit(self):
        r = self.client.post(self.url)
        copy = Event.objects.get(title="Copy of Hack")
        self.assertRedirects(r, reverse("edit_event", args=[copy.id]))
        self.assertNotEqual(copy.id, self.event.id)
        self.assertEqual(copy.organizer, self.org)
        self.assertEqual(copy.status, "upcoming")
        self.assertEqual(copy.type, "Competition")
        self.assertEqual(copy.individual_fee, 300)
        self.assertEqual(copy.start_datetime, self.event.start_datetime)
        self.assertEqual(sorted(copy.team_fees.values_list("size", "amount")), [(2, 800), (3, 1100)])
        self.assertEqual(copy.speakers.count(), 1)
        self.assertEqual(copy.schedule.count(), 1)
        self.assertEqual(Event.objects.count(), 2)

    def test_registrations_are_not_copied(self):
        self.client.post(self.url)
        copy = Event.objects.get(title="Copy of Hack")
        self.assertEqual(copy.registrations.count(), 0)
        self.assertEqual(self.event.registrations.count(), 1)

    def test_original_is_not_changed(self):
        self.client.post(self.url)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "Hack")
        self.assertEqual(self.event.team_fees.count(), 2)

    def test_cancelled_event_copy_is_upcoming(self):
        Event.objects.filter(pk=self.event.pk).update(status="cancelled")
        self.client.post(self.url)
        self.assertEqual(Event.objects.get(title="Copy of Hack").status, "upcoming")

    def test_past_event_dates_move_forward_in_whole_weeks(self):
        now = timezone.now()
        Event.objects.filter(pk=self.event.pk).update(
            start_datetime=now - timedelta(days=20), end_datetime=now - timedelta(days=20) + timedelta(hours=3),
            registration_deadline=now - timedelta(days=23),
        )
        self.client.post(self.url)
        copy = Event.objects.get(title="Copy of Hack")
        self.assertGreater(copy.start_datetime, now)
        self.assertEqual((copy.end_datetime - copy.start_datetime), timedelta(hours=3))
        self.event.refresh_from_db()
        self.assertEqual((copy.start_datetime - self.event.start_datetime).days % 7, 0)

    def test_success_message(self):
        r = self.client.post(self.url)
        texts = [str(m) for m in get_messages(r.wsgi_request)]
        self.assertIn("Event duplicated. Check the dates and details before sharing it.", texts)

    def test_other_organizer_blocked(self):
        self.client.force_login(self.org2)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Event.objects.count(), 1)

    def test_student_blocked(self):
        self.client.force_login(self.stu)
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Event.objects.count(), 1)

    def test_get_not_allowed(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)
        self.assertEqual(Event.objects.count(), 1)

    def test_missing_event_404(self):
        r = self.client.post(reverse("duplicate_event", args=[9999]))
        self.assertEqual(r.status_code, 404)