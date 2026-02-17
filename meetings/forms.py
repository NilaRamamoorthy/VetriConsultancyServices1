from django import forms
from .models import Meeting


class MeetingScheduleForm(forms.ModelForm):
    class Meta:
        model = Meeting
        fields = ["scheduled_at", "duration_minutes", "meeting_link", "notes"]

        widgets = {
            "scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-control", "min": 15, "max": 120}),
            "meeting_link": forms.URLInput(attrs={"class": "form-control", "placeholder": "Optional meeting link"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Optional notes"}),
        }


from django import forms
from .models import MockInterview

# ----------------------
# Candidate request mock interview form
# ----------------------
# meetings/forms.py
from django import forms
from .models import MockInterview

class MockInterviewRequestForm(forms.ModelForm):
    class Meta:
        model = MockInterview
        fields = ["interview_type", "target_role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.update({"class": "form-control"})

# ----------------------
# Admin update mock interview form
# ----------------------
class MockInterviewAdminUpdateForm(forms.ModelForm):
    class Meta:
        model = MockInterview
        fields = ["scheduled_at", "meeting_link", "status", "feedback_report", "notes"]

        widgets = {
            "scheduled_at": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "meeting_link": forms.URLInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

