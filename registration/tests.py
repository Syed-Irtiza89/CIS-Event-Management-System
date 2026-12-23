from django.contrib.messages import get_messages
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from events.models import Event, Registration, TeamFee, UserProfile
from .forms import EventForm

def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user

def msgs(response):
    return [str(m) for m in get_messages(response.wsgi_request)]

class BaseTest(TestCase):
    def setUp(self):
        self.org = make_user("org1", UserProfile.ROLE_ORGANIZER)
        self.org2 = make_user("org2", UserProfile.ROLE_ORGANIZER)
        self.stu = make_user("stu1", UserProfile.ROLE_STUDENT)
        self.stu2 = make_user("stu2", UserProfile.ROLE_STUDENT)
        now = timezone.now()
        self.event = Event.objects.create(
            title="Test", description="d", venue="v",
            start_datetime=now + timedelta(days=2),
            end_datetime=now + timedelta(days=2, hours=2),
            capacity=1, organizer=self.org,
        )
        self.form_data = {
            "type": "Event", "category": "Workshop", "title": "New",
            "short_description": "s", "description": "d", "venue": "v", "capacity": 10,
            "start_datetime": (now + timedelta(days=5)).strftime("%Y-%m-%d %H:%M"),
            "end_datetime": (now + timedelta(days=5, hours=2)).strftime("%Y-%m-%d %H:%M"),
            "registration_deadline": (now + timedelta(days=3)).strftime("%Y-%m-%d %H:%M"),
            "fee_mode": "free",
        }

    def data(self, **over):
        d = dict(self.form_data)
        d.update(over)
        return d


class StudentRegistrationTests(BaseTest):
    def go(self, user, name):
        self.client.force_login(user)
        return self.client.post(f"/events/{self.event.id}/{name}/")

    def test_student_can_register(self):
        r = self.go(self.stu, "register")
        self.assertRedirects(r, f"/events/{self.event.id}/", fetch_redirect_response=False)
        self.assertEqual(self.event.registrations.count(), 1)

    def test_duplicate_registration_rejected(self):
        self.go(self.stu, "register")
        r = self.go(self.stu, "register")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.event.registrations.count(), 1)
        self.assertTrue(any("already" in m for m in msgs(r)))

    def test_full_event_rejected(self):
        Registration.objects.create(event=self.event, student=self.stu)
        r = self.go(self.stu2, "register")
        self.assertFalse(Registration.objects.filter(student=self.stu2).exists())
        self.assertTrue(any("full" in m.lower() for m in msgs(r)))

    def test_organizer_cannot_register(self):
        r = self.go(self.org, "register")
        self.assertEqual(Registration.objects.count(), 0)
        self.assertTrue(any("students" in m.lower() for m in msgs(r)))

    def test_started_event_rejected(self):
        self.event.start_datetime = timezone.now() - timedelta(hours=1)
        self.event.save()
        r = self.go(self.stu, "register")
        self.assertEqual(Registration.objects.count(), 0)
        self.assertTrue(any("started" in m for m in msgs(r)))

    def test_cancel_registration(self):
        Registration.objects.create(event=self.event, student=self.stu)
        self.go(self.stu, "cancel")
        self.assertEqual(Registration.objects.count(), 0)
        r = self.go(self.stu, "cancel")
        self.assertTrue(any("not registered" in m for m in msgs(r)))

    def test_register_requires_login(self):
        r = self.client.post(f"/events/{self.event.id}/register/")
        self.assertEqual(r.status_code, 302)


class OrganizerTests(BaseTest):
    def test_organizer_can_create_event(self):
        self.client.force_login(self.org)
        r = self.client.post("/organizer/events/create/", self.form_data)
        self.assertRedirects(r, "/organizer/events/", fetch_redirect_response=False)
        self.assertTrue(Event.objects.filter(title="New").exists())

    def test_student_cannot_create_event(self):
        self.client.force_login(self.stu)
        r = self.client.post("/organizer/events/create/", self.form_data)
        self.assertEqual(r.status_code, 403)

    def test_past_start_rejected(self):
        self.client.force_login(self.org)
        self.form_data["start_datetime"] = "2020-01-01 10:00"
        self.form_data["end_datetime"] = "2020-01-01 12:00"
        r = self.client.post("/organizer/events/create/", self.form_data)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Event.objects.filter(title="New").exists())

    def test_create_form_page(self):
        self.client.force_login(self.org)
        self.assertEqual(self.client.get("/organizer/events/create/").status_code, 200)

    def test_other_organizer_cannot_edit(self):
        self.client.force_login(self.org2)
        r = self.client.post(f"/organizer/events/{self.event.id}/edit/", self.form_data)
        self.assertEqual(r.status_code, 403)

    def test_edit_form_is_prefilled(self):
        self.client.force_login(self.org)
        r = self.client.get(f"/organizer/events/{self.event.id}/edit/")
        self.assertContains(r, "Test")

    def test_edit_event_saves(self):
        self.client.force_login(self.org)
        r = self.client.post(f"/organizer/events/{self.event.id}/edit/", self.form_data)
        self.assertEqual(r.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "New")

    def test_edit_started_event_allowed(self):
        now = timezone.now()
        self.event.start_datetime = now - timedelta(hours=1)
        self.event.end_datetime = now + timedelta(hours=1)
        self.event.save()
        self.client.force_login(self.org)
        data = dict(self.form_data)
        data["title"] = "Renamed"
        data["start_datetime"] = timezone.localtime(self.event.start_datetime).strftime("%Y-%m-%d %H:%M")
        data["end_datetime"] = timezone.localtime(self.event.end_datetime).strftime("%Y-%m-%d %H:%M")
        data["registration_deadline"] = data["start_datetime"]
        r = self.client.post(f"/organizer/events/{self.event.id}/edit/", data)
        self.assertEqual(r.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "Renamed")

    def test_cancel_event_sets_status(self):
        self.client.force_login(self.org)
        r = self.client.post(f"/organizer/events/{self.event.id}/cancel/")
        self.assertEqual(r.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, Event.STATUS_CANCELLED)

    def test_cancel_event_twice_gives_message(self):
        self.client.force_login(self.org)
        self.client.post(f"/organizer/events/{self.event.id}/cancel/")
        r = self.client.post(f"/organizer/events/{self.event.id}/cancel/")
        self.assertTrue(any("already cancelled" in m for m in msgs(r)))

    def test_participants_list(self):
        Registration.objects.create(event=self.event, student=self.stu)
        self.client.force_login(self.org)
        r = self.client.get(f"/organizer/events/{self.event.id}/participants/")
        self.assertEqual(r.json()["count"], 1)

    def test_organizer_can_delete_own_event(self):
        Registration.objects.create(event=self.event, student=self.stu)
        self.client.force_login(self.org)
        r = self.client.post(f"/organizer/events/{self.event.id}/delete/")
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Event.objects.filter(id=self.event.id).exists())
        self.assertEqual(Registration.objects.count(), 0)

    def test_other_organizer_cannot_delete(self):
        self.client.force_login(self.org2)
        r = self.client.post(f"/organizer/events/{self.event.id}/delete/")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(Event.objects.filter(id=self.event.id).exists())

    def test_student_cannot_delete(self):
        self.client.force_login(self.stu)
        r = self.client.post(f"/organizer/events/{self.event.id}/delete/")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(Event.objects.filter(id=self.event.id).exists())

class EventFormTests(BaseTest):
    PAY = {"account_title": "CIS", "account_number": "0312-1234567", "bank_name": "JazzCash"}

    def test_valid_free_event(self):
        form = EventForm(self.data())
        self.assertTrue(form.is_valid(), form.errors)

    def test_deadline_after_start_rejected(self):
        later = (timezone.now() + timedelta(days=9)).strftime("%Y-%m-%d %H:%M")
        form = EventForm(self.data(registration_deadline=later))
        self.assertFalse(form.is_valid())
        self.assertIn("registration_deadline", form.errors)

    def test_deadline_is_required(self):
        d = self.data()
        del d["registration_deadline"]
        self.assertFalse(EventForm(d).is_valid())

    def test_category_must_match_type(self):
        form = EventForm(self.data(category="Hackathon"))
        self.assertFalse(form.is_valid())
        self.assertIn("category", form.errors)

    def test_competition_needs_individual_or_teams(self):
        form = EventForm(self.data(type="Competition", category="Hackathon"))
        self.assertFalse(form.is_valid())

    def test_team_max_below_min_rejected(self):
        form = EventForm(self.data(type="Competition", category="Hackathon",
                                   allow_teams="on", team_min=5, team_max=3))
        self.assertFalse(form.is_valid())
        self.assertIn("team_max", form.errors)

    def test_paid_event_needs_fee_and_account(self):
        self.assertFalse(EventForm(self.data(fee_mode="paid", fee_amount=0, **self.PAY)).is_valid())
        self.assertFalse(EventForm(self.data(fee_mode="paid", fee_amount=500)).is_valid())
        self.assertTrue(EventForm(self.data(fee_mode="paid", fee_amount=500, **self.PAY)).is_valid())

    def test_competition_team_fees_saved(self):
        form = EventForm(self.data(type="Competition", category="Hackathon", allow_individual="on",
                                   allow_teams="on", team_min=2, team_max=3, fee_mode="paid",
                                   individual_fee=500, team_fee_2=1000, team_fee_3=1400, **self.PAY))
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save(commit=False)
        event.organizer = self.org
        event.save()
        form.sync_team_fees(event)
        self.assertEqual({t.size: t.amount for t in event.team_fees.all()}, {2: 1000, 3: 1400})
        self.assertTrue(event.is_paid)
        self.assertEqual((event.team_min_size, event.team_max_size), (2, 3))

    def test_missing_team_fee_rejected(self):
        form = EventForm(self.data(type="Competition", category="Hackathon", allow_teams="on",
                                   team_min=2, team_max=3, fee_mode="paid", individual_fee=500,
                                   team_fee_2=1000, **self.PAY))
        self.assertFalse(form.is_valid())

    def test_changing_team_range_removes_old_rows(self):
        form = EventForm(self.data(type="Competition", category="Hackathon", allow_teams="on",
                                   team_min=2, team_max=4, fee_mode="paid", team_fee_2=1, team_fee_3=2,
                                   team_fee_4=3, **self.PAY))
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save(commit=False)
        event.organizer = self.org
        event.save()
        form.sync_team_fees(event)
        self.assertEqual(event.team_fees.count(), 3)
        again = EventForm(self.data(type="Competition", category="Hackathon", allow_teams="on",
                                    team_min=2, team_max=3, fee_mode="paid", team_fee_2=1, team_fee_3=2,
                                    **self.PAY), instance=event)
        self.assertTrue(again.is_valid(), again.errors)
        again.save()
        self.assertEqual(sorted(event.team_fees.values_list("size", flat=True)), [2, 3])

    def test_free_event_zeroes_fees(self):
        form = EventForm(self.data(fee_amount=999, account_title="x"))
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save(commit=False)
        self.assertEqual(event.fee_amount, 0)
        self.assertEqual(event.account_title, "")
        self.assertFalse(event.is_paid)



class PageTests(BaseTest):
    def test_event_detail_page(self):
        r = self.client.get(f"/events/{self.event.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Test")

    def test_my_registrations_page(self):
        Registration.objects.create(event=self.event, student=self.stu)
        self.client.force_login(self.stu)
        r = self.client.get("/my-registrations/")
        self.assertContains(r, "Test")

    def test_organizer_events_blocks_students(self):
        self.client.force_login(self.stu)
        self.assertEqual(self.client.get("/organizer/events/").status_code, 403)
        self.client.force_login(self.org)
        self.assertContains(self.client.get("/organizer/events/"), "Test")