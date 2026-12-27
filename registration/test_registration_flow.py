import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from events.models import Event, Registration, TeamFee, TeamMember, UserProfile

TEMP_MEDIA = tempfile.mkdtemp()


def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user


def msgs(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


def png(name="proof.png", size=(10, 10)):
    buf = BytesIO()
    Image.new("RGB", size, "white").save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def member(n, cnic=None):
    cnic = cnic or f"42101-{1234560 + n}-1"
    return {
        f"member_{n}_name": f"Person {n}",
        f"member_{n}_phone": f"0300-{1234560 + n}",
        f"member_{n}_cnic": cnic,
        f"member_{n}_email": f"p{n}@example.com",
    }


def individual_data(**extra):
    data = {"format": "individual"}
    data.update(member(1))
    data.update(extra)
    return data


def team_data(size=3, team_name="Alpha", **extra):
    data = {"format": "team", "team_name": team_name, "team_size": str(size)}
    for n in range(1, size + 1):
        data.update(member(n))
    data.update(extra)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class RegistrationFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.org = make_user("org", "organizer")
        self.stu = make_user("stu", "student")
        self.stu2 = make_user("stu2", "student")
        self.event = self.new_event()
        self.client.force_login(self.stu)

    def new_event(self, **kw):
        now = timezone.now()
        values = dict(
            title="Workshop", description="d", venue="Hall", capacity=10,
            start_datetime=now + timedelta(days=5), end_datetime=now + timedelta(days=5, hours=2),
            registration_deadline=now + timedelta(days=3), organizer=self.org,
            allow_individual=True, allow_teams=False,
        )
        values.update(kw)
        return Event.objects.create(**values)

    def paid_event(self, **kw):
        values = dict(is_paid=True, fee_amount=500, account_title="CIS", account_number="123", bank_name="HBL")
        values.update(kw)
        return self.new_event(**values)

    def competition(self, **kw):
        values = dict(type="Competition", category="Hackathon", allow_individual=True, allow_teams=True,
                      team_min_size=2, team_max_size=4, is_paid=True, individual_fee=300,
                      account_title="CIS", account_number="123", bank_name="HBL")
        values.update(kw)
        event = self.new_event(**values)
        for size, amount in ((2, 800), (3, 1100), (4, 1400)):
            TeamFee.objects.create(event=event, size=size, amount=amount)
        return event

    def post(self, event, data, **files):
        return self.client.post(reverse("register", args=[event.id]), {**data, **files})

    # ---------- pages ----------
    def test_register_page_loads(self):
        r = self.client.get(reverse("register", args=[self.event.id]))
        self.assertEqual(r.status_code, 200)

    def test_register_page_needs_login(self):
        self.client.logout()
        r = self.client.get(reverse("register", args=[self.event.id]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Registration.objects.count(), 0)

    # ---------- free individual ----------
    def test_free_individual_registration(self):
        r = self.post(self.event, individual_data())
        self.assertRedirects(r, reverse("event_detail", args=[self.event.id]))
        reg = Registration.objects.get(event=self.event, student=self.stu)
        self.assertEqual(reg.payment_status, "free")
        self.assertEqual(reg.total_fee, 0)
        self.assertEqual(reg.team_size, 1)
        self.assertEqual(reg.members.count(), 1)
        self.assertTrue(reg.members.get().is_leader)

    def test_success_message_shown(self):
        r = self.post(self.event, individual_data())
        self.assertIn("You are registered for Workshop.", msgs(r))

    def test_cannot_register_twice(self):
        self.post(self.event, individual_data())
        r = self.post(self.event, individual_data(**member(1, "42101-9999999-9")))
        self.assertEqual(Registration.objects.count(), 1)
        self.assertIn("You are already registered for this event.", msgs(r))

    def test_get_does_not_register(self):
        self.client.get(reverse("register", args=[self.event.id]))
        self.assertEqual(Registration.objects.count(), 0)

    def test_organizer_cannot_register(self):
        self.client.force_login(self.org)
        r = self.post(self.event, individual_data())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Only students can register for events.", msgs(r))

    # ---------- event state ----------
    def test_full_event(self):
        event = self.new_event(capacity=1)
        self.post(event, individual_data())
        self.client.force_login(self.stu2)
        r = self.post(event, individual_data(**member(1, "42101-7777777-7")))
        self.assertEqual(Registration.objects.filter(event=event).count(), 1)
        self.assertIn("This event is already full.", msgs(r))

    def test_cancelled_event(self):
        event = self.new_event(status="cancelled")
        r = self.post(event, individual_data())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Cannot register for a cancelled or completed event.", msgs(r))

    def test_deadline_passed(self):
        event = self.new_event(registration_deadline=timezone.now() - timedelta(hours=1))
        r = self.post(event, individual_data())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Registration deadline has passed.", msgs(r))

    def test_event_already_started(self):
        now = timezone.now()
        event = self.new_event(start_datetime=now - timedelta(hours=1), end_datetime=now + timedelta(hours=1),
                               registration_deadline=None)
        r = self.post(event, individual_data())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("This event has already started.", msgs(r))

    # ---------- format rules ----------
    def test_team_not_allowed_on_plain_event(self):
        r = self.post(self.event, team_data(2))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("This event does not allow team registration.", msgs(r))

    def test_individual_not_allowed_when_teams_only(self):
        event = self.competition(allow_individual=False)
        r = self.post(event, individual_data(), payment_screenshot=png(), **{"transaction_id": "T1"})
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("This event does not allow individual registration.", msgs(r))

    def test_bad_format_value(self):
        r = self.post(self.event, individual_data(format="group"))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Choose individual or team registration.", msgs(r))

    # ---------- member validation ----------
    def test_missing_member_fields(self):
        data = individual_data()
        data["member_1_name"] = ""
        data["member_1_email"] = ""
        r = self.post(self.event, data)
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Member 1: name is required.", msgs(r))
        self.assertIn("Member 1: email is required.", msgs(r))

    def test_bad_phone_and_cnic_format(self):
        data = individual_data()
        data["member_1_phone"] = "12345"
        data["member_1_cnic"] = "4210112345671"
        r = self.post(self.event, data)
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Member 1: phone must look like 03XX-XXXXXXX.", msgs(r))
        self.assertIn("Member 1: CNIC must look like XXXXX-XXXXXXX-X.", msgs(r))

    def test_bad_email(self):
        data = individual_data()
        data["member_1_email"] = "nope"
        r = self.post(self.event, data)
        self.assertIn("Member 1: enter a valid email.", msgs(r))

    def test_cnic_unique_per_event(self):
        self.post(self.event, individual_data())
        self.client.force_login(self.stu2)
        r = self.post(self.event, individual_data())  # same CNIC as first student
        self.assertEqual(Registration.objects.count(), 1)
        self.assertIn("Member 1: this CNIC is already registered for this event.", msgs(r))

    def test_cnic_same_on_different_events_is_ok(self):
        other = self.new_event(title="Other")
        self.post(self.event, individual_data())
        self.client.force_login(self.stu2)
        self.post(other, individual_data())
        self.assertEqual(Registration.objects.count(), 2)

    def test_error_messages_never_contain_the_cnic(self):
        self.post(self.event, individual_data())
        self.client.force_login(self.stu2)
        r = self.post(self.event, individual_data())
        for text in msgs(r):
            self.assertNotIn("42101-1234561-1", text)

    # ---------- teams ----------
    def test_team_registration_paid(self):
        event = self.competition()
        r = self.post(event, team_data(3, transaction_id="TX123"), payment_screenshot=png())
        self.assertRedirects(r, reverse("event_detail", args=[event.id]))
        reg = Registration.objects.get(event=event)
        self.assertEqual(reg.team_name, "Alpha")
        self.assertEqual(reg.team_size, 3)
        self.assertEqual(reg.total_fee, 1100)
        self.assertEqual(reg.payment_status, "pending")
        self.assertEqual(reg.transaction_id, "TX123")
        self.assertTrue(reg.payment_proof.name.startswith("payments/"))
        self.assertEqual(reg.members.count(), 3)
        self.assertEqual(reg.members.filter(is_leader=True).count(), 1)
        self.assertEqual(reg.leader.name, "Person 1")

    def test_team_too_small_or_big(self):
        event = self.competition()
        for size in (1, 5):
            data = team_data(2, team_size=str(size), transaction_id="T")
            r = self.post(event, data, payment_screenshot=png())
            self.assertIn("Team size must be between 2 and 4.", msgs(r))
        self.assertEqual(Registration.objects.count(), 0)

    def test_team_size_not_a_number(self):
        event = self.competition()
        r = self.post(event, team_data(2, team_size="abc", transaction_id="T"), payment_screenshot=png())
        self.assertIn("Choose a valid team size.", msgs(r))

    def test_team_name_required(self):
        event = self.competition()
        r = self.post(event, team_data(2, team_name="  ", transaction_id="T"), payment_screenshot=png())
        self.assertIn("Team name is required.", msgs(r))
        self.assertEqual(Registration.objects.count(), 0)

    def test_duplicate_cnic_inside_team(self):
        event = self.competition()
        data = team_data(2, transaction_id="T")
        data["member_2_cnic"] = data["member_1_cnic"]
        r = self.post(event, data, payment_screenshot=png())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Member 2: this CNIC is already used by another member of your team.", msgs(r))

    def test_team_member_cnic_blocked_in_other_registration(self):
        event = self.competition()
        self.post(event, individual_data(transaction_id="T1"), payment_screenshot=png())
        self.client.force_login(self.stu2)
        data = team_data(2, transaction_id="T2")
        data["member_1_cnic"] = "42101-5555555-5"
        data["member_2_cnic"] = "42101-1234561-1"  # CNIC of the first student
        r = self.post(event, data, payment_screenshot=png())
        self.assertEqual(Registration.objects.count(), 1)
        self.assertIn("Member 2: this CNIC is already registered for this event.", msgs(r))

    def test_browser_cannot_set_fee(self):
        event = self.competition()
        self.post(event, team_data(2, transaction_id="T", total_fee="1", fee="1"), payment_screenshot=png())
        self.assertEqual(Registration.objects.get().total_fee, 800)

    # ---------- paid individual ----------
    def test_paid_individual_plain_event(self):
        event = self.paid_event()
        self.post(event, individual_data(transaction_id="TX9"), payment_screenshot=png())
        reg = Registration.objects.get()
        self.assertEqual(reg.total_fee, 500)
        self.assertEqual(reg.payment_status, "pending")

    def test_paid_competition_individual_uses_individual_fee(self):
        event = self.competition()
        self.post(event, individual_data(transaction_id="TX9"), payment_screenshot=png())
        self.assertEqual(Registration.objects.get().total_fee, 300)

    def test_paid_needs_transaction_id(self):
        event = self.paid_event()
        r = self.post(event, individual_data(), payment_screenshot=png())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Transaction ID is required for paid events.", msgs(r))

    def test_paid_needs_screenshot(self):
        event = self.paid_event()
        r = self.post(event, individual_data(transaction_id="TX9"))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Payment screenshot is required for paid events.", msgs(r))

    def test_screenshot_must_be_an_image(self):
        event = self.paid_event()
        fake = SimpleUploadedFile("proof.png", b"not an image", content_type="image/png")
        r = self.post(event, individual_data(transaction_id="TX9"), payment_screenshot=fake)
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Payment screenshot must be a valid image file.", msgs(r))

    def test_screenshot_too_big(self):
        event = self.paid_event()
        big = SimpleUploadedFile("big.png", b"x" * (2 * 1024 * 1024 + 1), content_type="image/png")
        r = self.post(event, individual_data(transaction_id="TX9"), payment_screenshot=big)
        self.assertEqual(Registration.objects.count(), 0)
        self.assertIn("Payment screenshot must be under 2 MB.", msgs(r))

    def test_free_event_ignores_payment_fields(self):
        self.post(self.event, individual_data(transaction_id="TX9"), payment_screenshot=png())
        reg = Registration.objects.get()
        self.assertEqual(reg.payment_status, "free")
        self.assertEqual(reg.transaction_id, "")
        self.assertFalse(reg.payment_proof)

    # ---------- failed attempts leave nothing behind ----------
    def test_failed_member_validation_leaves_no_registration_or_members(self):
        data = team_data(3)
        data["member_3_email"] = ""
        event = self.competition()
        self.post(event, {**data, "transaction_id": "T"}, payment_screenshot=png())
        self.assertEqual(Registration.objects.count(), 0)
        self.assertEqual(TeamMember.objects.count(), 0)

    # ---------- cancel ----------
    def test_cancel_removes_registration_and_members(self):
        self.post(self.event, individual_data())
        r = self.client.post(reverse("cancel", args=[self.event.id]))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertEqual(TeamMember.objects.count(), 0)
        self.assertRedirects(r, reverse("event_detail", args=[self.event.id]))

    def test_cancel_when_not_registered(self):
        r = self.client.post(reverse("cancel", args=[self.event.id]))
        self.assertIn("You are not registered for this event.", msgs(r))