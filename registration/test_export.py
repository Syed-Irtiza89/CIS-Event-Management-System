import csv
import io
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from events.models import Event, Registration, TeamMember, UserProfile


def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user


class ExportTests(TestCase):
    def setUp(self):
        self.org = make_user("org", "organizer")
        self.org2 = make_user("org2", "organizer")
        self.stu = make_user("stu", "student")
        self.stu2 = make_user("stu2", "student")
        now = timezone.now()
        values = dict(
            description="d", venue="Hall", capacity=10,
            start_datetime=now + timedelta(days=5), end_datetime=now + timedelta(days=5, hours=2),
            registration_deadline=now + timedelta(days=3), organizer=self.org,
        )
        self.event = Event.objects.create(title="One", **values)
        self.other = Event.objects.create(title="Two", **values)
        r1 = Registration.objects.create(event=self.event, student=self.stu, team_name="Alpha", team_size=2,
                                         total_fee=800, payment_status="pending", transaction_id="TX1")
        TeamMember.objects.bulk_create([
            TeamMember(registration=r1, name="Lead", phone="0300-1111111", cnic="42101-1111111-1",
                       email="l@x.com", is_leader=True),
            TeamMember(registration=r1, name="=HYPERLINK(1)", phone="0300-2222222", cnic="42101-2222222-2",
                       email="m@x.com"),
        ])
        r2 = Registration.objects.create(event=self.other, student=self.stu2)
        TeamMember.objects.bulk_create([
            TeamMember(registration=r2, name="Elsewhere", phone="0300-3333333", cnic="42101-3333333-3",
                       email="e@x.com", is_leader=True),
        ])
        self.url = reverse("participants_export", args=[self.event.id])
        self.client.force_login(self.org)

    def rows(self, response):
        return list(csv.reader(io.StringIO(response.content.decode())))

    def test_owner_gets_csv_with_full_cnic(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/csv")
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertEqual(r["Cache-Control"], "no-store")
        rows = self.rows(r)
        self.assertEqual(rows[0][7], "CNIC")
        self.assertEqual(len(rows), 3)  # header + 2 members
        self.assertEqual(rows[1][4], "Leader")
        self.assertEqual(rows[1][7], "42101-1111111-1")
        self.assertEqual(rows[1][10], "pending")

    def test_only_this_events_people(self):
        r = self.client.get(self.url)
        self.assertNotIn("Elsewhere", r.content.decode())
        self.assertNotIn("42101-3333333-3", r.content.decode())

    def test_formula_names_are_neutralised(self):
        rows = self.rows(self.client.get(self.url))
        self.assertEqual(rows[2][5], "'=HYPERLINK(1)")

    def test_other_organizer_blocked(self):
        self.client.force_login(self.org2)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn("42101", r.content.decode())

    def test_student_blocked(self):
        self.client.force_login(self.stu)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn("42101", r.content.decode())

    def test_anonymous_redirected(self):
        self.client.logout()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)

    def test_post_not_allowed(self):
        r = self.client.post(self.url)
        self.assertEqual(r.status_code, 405)

    def test_missing_event_404(self):
        r = self.client.get(reverse("participants_export", args=[9999]))
        self.assertEqual(r.status_code, 404)

    def test_participants_json_still_has_no_cnic(self):
        r = self.client.get(reverse("participants", args=[self.event.id]))
        self.assertNotIn("42101", r.content.decode())

    def test_empty_event_gives_header_only(self):
        empty = Event.objects.create(title="Empty", description="d", venue="v", capacity=5,
                                     start_datetime=timezone.now() + timedelta(days=2),
                                     end_datetime=timezone.now() + timedelta(days=2, hours=1),
                                     organizer=self.org)
        rows = self.rows(self.client.get(reverse("participants_export", args=[empty.id])))
        self.assertEqual(len(rows), 1)