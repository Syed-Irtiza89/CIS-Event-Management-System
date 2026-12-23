from django.contrib.messages import get_messages
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from events.models import Event, Registration, UserProfile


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
            "title": "New", "description": "d", "venue": "v",
            "start_datetime": (now + timedelta(days=5)).strftime("%Y-%m-%d %H:%M"),
            "end_datetime": (now + timedelta(days=5, hours=2)).strftime("%Y-%m-%d %H:%M"),
            "capacity": 10,
        }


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