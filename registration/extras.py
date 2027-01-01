"""Speakers and schedule rows posted by the create/edit event pages.

Student 5's pages post repeated fields:
  speaker_name, speaker_title, speaker_bio  (and speaker_photo)
  sch_start, sch_end, sch_title, sch_desc
"""
from datetime import datetime

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from events.models import ScheduleItem, Speaker

SPEAKER_CATEGORIES = ["Seminar", "Conference"]
MAX_PHOTO_BYTES = 2 * 1024 * 1024


def _clean_time(text):
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            pass
    raise ValueError


def _photo_for_row(files, n, total_rows, names_count):
    """Photo for speaker row n (1-based).

    Best: the page names each file input speaker_photo_<n>.
    Fallback: plain speaker_photo inputs, used only when every row sent one
    (browsers skip empty file inputs, so otherwise we can't tell whose photo it is).
    """
    photo = files.get(f"speaker_photo_{n}")
    if photo:
        return photo
    plain = files.getlist("speaker_photo") if hasattr(files, "getlist") else []
    if plain and len(plain) == names_count:
        return plain[n - 1]
    return None


def read_speakers(post, files, category):
    """Return (rows, errors). Rows are dicts: name, title, bio, photo."""
    if category not in SPEAKER_CATEGORIES:
        return [], []
    names = post.getlist("speaker_name")
    titles = post.getlist("speaker_title")
    bios = post.getlist("speaker_bio")
    rows, errors = [], []
    for i, raw_name in enumerate(names):
        n = i + 1
        name = raw_name.strip()
        title = (titles[i] if i < len(titles) else "").strip()
        bio = (bios[i] if i < len(bios) else "").strip()
        photo = _photo_for_row(files, n, len(names), len(names))
        if not (name or title or bio or photo):
            continue  # empty row
        if not name:
            errors.append(f"Speaker {n}: name is required.")
            continue
        if len(name) > 120:
            errors.append(f"Speaker {n}: name is too long.")
        if len(title) > 160:
            errors.append(f"Speaker {n}: designation is too long.")
        if photo is not None:
            if photo.size > MAX_PHOTO_BYTES:
                errors.append(f"Speaker {n}: photo must be under 2 MB.")
                photo = None
            else:
                try:
                    forms.ImageField().clean(photo)
                    photo.seek(0)
                except ValidationError:
                    errors.append(f"Speaker {n}: photo must be a valid image file.")
                    photo = None
        rows.append({"name": name, "title": title, "bio": bio, "photo": photo})
    if not rows and not errors:
        errors.append(f"A {category.lower()} needs at least one speaker.")
    return rows, errors


def read_schedule(post):
    """Return (rows, errors). Rows are dicts: start, end, title, description."""
    starts = post.getlist("sch_start")
    ends = post.getlist("sch_end")
    titles = post.getlist("sch_title")
    descs = post.getlist("sch_desc")
    rows, errors = [], []
    for i in range(max(len(starts), len(ends), len(titles), len(descs))):
        n = i + 1
        start_text = (starts[i] if i < len(starts) else "").strip()
        end_text = (ends[i] if i < len(ends) else "").strip()
        title = (titles[i] if i < len(titles) else "").strip()
        desc = (descs[i] if i < len(descs) else "").strip()
        if not (start_text or end_text or title or desc):
            continue
        if not title:
            errors.append(f"Schedule row {n}: title is required.")
            continue
        if len(title) > 120:
            errors.append(f"Schedule row {n}: title is too long.")
        if len(desc) > 200:
            errors.append(f"Schedule row {n}: description is too long.")
        try:
            start = _clean_time(start_text)
            end = _clean_time(end_text)
        except ValueError:
            errors.append(f"Schedule row {n}: use a time like 14:30.")
            continue
        if start is None:
            errors.append(f"Schedule row {n}: start time is required.")
            continue
        if end is not None and end <= start:
            errors.append(f"Schedule row {n}: end time must be after the start time.")
            continue
        rows.append({"start": start, "end": end, "title": title, "description": desc})
    return rows, errors


def save_speakers_and_schedule(event, speakers, schedule):
    """Replace the event's speakers and schedule with the posted rows.

    A speaker who keeps the same name and uploads no new photo keeps the old photo.
    """
    with transaction.atomic():
        old_photos = {s.name: s.photo for s in event.speakers.all() if s.photo}
        event.speakers.all().delete()
        event.schedule.all().delete()
        for row in speakers:
            speaker = Speaker(event=event, name=row["name"], title=row["title"], bio=row["bio"])
            if row["photo"] is not None:
                speaker.photo = row["photo"]
            elif row["name"] in old_photos:
                speaker.photo = old_photos[row["name"]]
            speaker.save()
        ScheduleItem.objects.bulk_create([ScheduleItem(event=event, **row) for row in schedule])