from datetime import timedelta

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from events.models import Event, Registration, UserProfile


def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user


def msgs(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


class PaymentReviewTests(TestCase):
    def setUp(self):
        self.org = make_user("org", "organizer")
        self.org2 = make_user("org2", "organizer")
        self.stu = make_user("stu", "student")
        now = timezone.now()
        self.event = Event.objects.create(
            title="Paid", description="d", venue="Hall", capacity=10,
            start_datetime=now + timedelta(days=5), end_datetime=now + timedelta(days=5, hours=2),
            registration_deadline=now + timedelta(days=3), organizer=self.org,
            is_paid=True, fee_amount=500, account_title="CIS", account_number="1", bank_name="HBL",
        )
        self.reg = Registration.objects.create(
            event=self.event, student=self.stu, total_fee=500,
            payment_status="pending", transaction_id="TX1",
        )
        self.url = reverse("registration_review", args=[self.reg.id])
        self.client.force_login(self.org)

    def status(self):
        self.reg.refresh_from_db()
        return self.reg.payment_status

    def test_verify(self):
        r = self.client.post(self.url, {"action": "verify"})
        self.assertRedirects(r, reverse("organizer_events"))
        self.assertEqual(self.status(), "verified")
        self.assertIn("Payment verified for stu.", msgs(r))

    def test_reject(self):
        self.client.post(self.url, {"action": "reject"})
        self.assertEqual(self.status(), "rejected")

    def test_can_change_a_rejected_payment_to_verified(self):
        self.client.post(self.url, {"action": "reject"})
        self.client.post(self.url, {"action": "verify"})
        self.assertEqual(self.status(), "verified")

    def test_bad_action_changes_nothing(self):
        r = self.client.post(self.url, {"action": "delete"})
        self.assertEqual(self.status(), "pending")
        self.assertIn("Choose verify or reject.", msgs(r))

    def test_free_registration_cannot_be_reviewed(self):
        Registration.objects.filter(pk=self.reg.pk).update(payment_status="free")
        r = self.client.post(self.url, {"action": "verify"})
        self.assertEqual(self.status(), "free")
        self.assertIn("This registration is free, so there is no payment to review.", msgs(r))

    def test_other_organizer_is_blocked(self):
        self.client.force_login(self.org2)
        r = self.client.post(self.url, {"action": "verify"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.status(), "pending")

    def test_student_is_blocked(self):
        self.client.force_login(self.stu)
        r = self.client.post(self.url, {"action": "verify"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.status(), "pending")

    def test_anonymous_is_redirected_to_login(self):
        self.client.logout()
        r = self.client.post(self.url, {"action": "verify"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.status(), "pending")

    def test_get_not_allowed(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 405)

    def test_missing_registration_is_404(self):
        r = self.client.post(reverse("registration_review", args=[9999]), {"action": "verify"})
        self.assertEqual(r.status_code, 404)

    def test_participants_json_shows_payment_info_but_no_cnic(self):
        r = self.client.get(reverse("participants", args=[self.event.id]))
        person = r.json()["participants"][0]
        self.assertEqual(person["payment_status"], "pending")
        self.assertEqual(person["transaction_id"], "TX1")
        self.assertEqual(person["registration_id"], self.reg.id)
        self.assertNotIn("cnic", str(person).lower())
