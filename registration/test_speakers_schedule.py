import shutil
import tempfile
from datetime import time, timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from events.models import Event, ScheduleItem, Speaker, UserProfile

TEMP_MEDIA = tempfile.mkdtemp()


def make_user(username, role):
    user = User.objects.create_user(username=username, password="pass12345")
    UserProfile.objects.create(user=user, role=role)
    return user


def msgs(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


def png(name="p.png"):
    buf = BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def stamp(days, hours=0):
    return (timezone.localtime() + timedelta(days=days, hours=hours)).strftime("%Y-%m-%d %H:%M")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class SpeakerScheduleTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.org = make_user("org", "organizer")
        self.client.force_login(self.org)
        self.url = reverse("create_event")

    def base(self, **extra):
        data = {
            "type": "Event", "category": "Seminar", "title": "AI Talk", "short_description": "s",
            "description": "d", "venue": "Hall", "capacity": "50",
            "start_datetime": stamp(10), "end_datetime": stamp(10, 2), "registration_deadline": stamp(8),
            "allow_individual": "on", "fee_mode": "free",
        }
        data.update(extra)
        return data

    def speaker(self, **extra):
        data = {"speaker_name": ["Dr A"], "speaker_title": ["Prof"], "speaker_bio": ["Bio"]}
        data.update(extra)
        return data

    # ---------- speakers ----------
    def test_seminar_with_speaker_and_schedule(self):
        data = self.base(**self.speaker(), sch_start=["09:00", "10:30"], sch_end=["10:00", ""],
                         sch_title=["Opening", "Talk"], sch_desc=["", "Main talk"])
        r = self.client.post(self.url, data)
        self.assertRedirects(r, reverse("organizer_events"))
        event = Event.objects.get(title="AI Talk")
        self.assertEqual(event.speakers.get().name, "Dr A")
        items = list(event.schedule.order_by("start"))
        self.assertEqual([i.title for i in items], ["Opening", "Talk"])
        self.assertEqual(items[0].start, time(9, 0))
        self.assertEqual(items[0].end, time(10, 0))
        self.assertIsNone(items[1].end)

    def test_seminar_needs_a_speaker(self):
        r = self.client.post(self.url, self.base())
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("A seminar needs at least one speaker.", msgs(r))

    def test_conference_needs_a_speaker(self):
        r = self.client.post(self.url, self.base(category="Conference"))
        self.assertEqual(r.status_code, 400)
        self.assertIn("A conference needs at least one speaker.", msgs(r))

    def test_empty_speaker_rows_are_ignored_but_still_need_one(self):
        r = self.client.post(self.url, self.base(speaker_name=["", " "], speaker_title=["", ""], speaker_bio=["", ""]))
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("A seminar needs at least one speaker.", msgs(r))

    def test_workshop_does_not_need_or_keep_speakers(self):
        data = self.base(category="Workshop", **self.speaker())
        r = self.client.post(self.url, data)
        self.assertRedirects(r, reverse("organizer_events"))
        self.assertEqual(Speaker.objects.count(), 0)

    def test_speaker_row_without_name(self):
        data = self.base(speaker_name=["Dr A", ""], speaker_title=["x", "Prof"], speaker_bio=["", ""])
        r = self.client.post(self.url, data)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("Speaker 2: name is required.", msgs(r))

    def test_many_speakers(self):
        data = self.base(speaker_name=["A", "B", "C"], speaker_title=["", "", ""], speaker_bio=["", "", ""])
        self.client.post(self.url, data)
        self.assertEqual(Speaker.objects.count(), 3)

    def test_indexed_photo_goes_to_the_right_speaker(self):
        data = self.base(speaker_name=["A", "B"], speaker_title=["", ""], speaker_bio=["", ""],
                         speaker_photo_2=png())
        self.client.post(self.url, data)
        self.assertFalse(Speaker.objects.get(name="A").photo)
        self.assertTrue(Speaker.objects.get(name="B").photo)

    def test_plain_photos_used_only_when_every_row_has_one(self):
        data = self.base(speaker_name=["A", "B"], speaker_title=["", ""], speaker_bio=["", ""])
        data["speaker_photo"] = [png("a.png"), png("b.png")]
        self.client.post(self.url, data)
        self.assertTrue(Speaker.objects.get(name="A").photo)
        self.assertTrue(Speaker.objects.get(name="B").photo)

    def test_single_unmatched_plain_photo_is_not_guessed(self):
        data = self.base(speaker_name=["A", "B"], speaker_title=["", ""], speaker_bio=["", ""])
        data["speaker_photo"] = png()
        self.client.post(self.url, data)
        self.assertFalse(Speaker.objects.get(name="A").photo)
        self.assertFalse(Speaker.objects.get(name="B").photo)

    def test_fake_photo_rejected(self):
        fake = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        r = self.client.post(self.url, self.base(**self.speaker(), speaker_photo_1=fake))
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("Speaker 1: photo must be a valid image file.", msgs(r))

    def test_big_photo_rejected(self):
        big = SimpleUploadedFile("x.png", b"x" * (2 * 1024 * 1024 + 1), content_type="image/png")
        r = self.client.post(self.url, self.base(**self.speaker(), speaker_photo_1=big))
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("Speaker 1: photo must be under 2 MB.", msgs(r))

    # ---------- schedule ----------
    def test_schedule_title_without_start(self):
        data = self.base(category="Workshop", sch_start=[""], sch_end=[""], sch_title=["Talk"], sch_desc=[""])
        r = self.client.post(self.url, data)
        self.assertEqual(Event.objects.count(), 0)
        self.assertIn("Schedule row 1: start time is required.", msgs(r))

    def test_schedule_end_before_start(self):
        data = self.base(category="Workshop", sch_start=["10:00"], sch_end=["09:00"], sch_title=["Talk"], sch_desc=[""])
        r = self.client.post(self.url, data)
        self.assertIn("Schedule row 1: end time must be after the start time.", msgs(r))

    def test_schedule_bad_time(self):
        data = self.base(category="Workshop", sch_start=["25:99"], sch_end=[""], sch_title=["Talk"], sch_desc=[""])
        r = self.client.post(self.url, data)
        self.assertIn("Schedule row 1: use a time like 14:30.", msgs(r))

    def test_schedule_row_without_title(self):
        data = self.base(category="Workshop", sch_start=["10:00"], sch_end=[""], sch_title=[""], sch_desc=["x"])
        r = self.client.post(self.url, data)
        self.assertIn("Schedule row 1: title is required.", msgs(r))

    def test_empty_schedule_rows_ignored(self):
        data = self.base(category="Workshop", sch_start=[""], sch_end=[""], sch_title=[""], sch_desc=[""])
        self.client.post(self.url, data)
        self.assertEqual(ScheduleItem.objects.count(), 0)
        self.assertEqual(Event.objects.count(), 1)

    def test_problem_in_form_and_speakers_shows_both(self):
        data = self.base(title="")
        r = self.client.post(self.url, data)
        self.assertEqual(r.status_code, 400)
        self.assertIn("A seminar needs at least one speaker.", msgs(r))

    # ---------- edit ----------
    def make_event(self):
        r = self.client.post(self.url, self.base(speaker_name=["Dr A"], speaker_title=["Prof"], speaker_bio=["Bio"],
                                                 speaker_photo_1=png(), sch_start=["09:00"], sch_end=[""],
                                                 sch_title=["Opening"], sch_desc=[""]))
        self.assertEqual(r.status_code, 302)
        return Event.objects.get(title="AI Talk")

    def test_edit_replaces_rows_and_keeps_photo_of_same_speaker(self):
        event = self.make_event()
        old_photo = event.speakers.get().photo.name
        data = self.base(speaker_name=["Dr A", "Dr B"], speaker_title=["Prof", ""], speaker_bio=["New bio", ""],
                         sch_start=["11:00"], sch_end=[""], sch_title=["Closing"], sch_desc=[""])
        r = self.client.post(reverse("edit_event", args=[event.id]), data)
        self.assertRedirects(r, reverse("organizer_events"))
        self.assertEqual(event.speakers.count(), 2)
        a = event.speakers.get(name="Dr A")
        self.assertEqual(a.bio, "New bio")
        self.assertEqual(a.photo.name, old_photo)
        self.assertEqual([i.title for i in event.schedule.all()], ["Closing"])

    def test_edit_with_error_keeps_old_rows(self):
        event = self.make_event()
        data = self.base(speaker_name=[""], speaker_title=[""], speaker_bio=[""])
        r = self.client.post(reverse("edit_event", args=[event.id]), data)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(event.speakers.get().name, "Dr A")
        self.assertEqual(event.schedule.count(), 1)

    def test_edit_changing_to_workshop_removes_speakers(self):
        event = self.make_event()
        r = self.client.post(reverse("edit_event", args=[event.id]), self.base(category="Workshop"))
        self.assertRedirects(r, reverse("organizer_events"))
        self.assertEqual(event.speakers.count(), 0)

    def test_other_organizer_cannot_edit_rows(self):
        event = self.make_event()
        other = make_user("org2", "organizer")
        self.client.force_login(other)
        r = self.client.post(reverse("edit_event", args=[event.id]), self.base(category="Workshop"))
        self.assertEqual(r.status_code, 403)
        self.assertEqual(event.speakers.count(), 1)