from django import forms
from django.utils import timezone
from events.models import Event


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "venue", "start_datetime", "end_datetime", "capacity"]

    def clean_start_datetime(self):
        start = self.cleaned_data["start_datetime"]
        if start <= timezone.now():
            raise forms.ValidationError("Start time must be in the future.")
        return start