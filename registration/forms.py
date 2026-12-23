from django import forms
from django.utils import timezone
from events.models import Event


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "venue", "start_datetime", "end_datetime", "capacity"]

    def clean_start_datetime(self):
        start = self.cleaned_data["start_datetime"]
        old = self.instance.start_datetime if self.instance.pk else None
        # editing without changing the start time is fine, even if it already started
        if old and old.replace(second=0, microsecond=0) == start.replace(second=0, microsecond=0):
            return start
        if start <= timezone.now():
            raise forms.ValidationError("Start time must be in the future.")
        return start