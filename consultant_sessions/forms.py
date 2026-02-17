from django import forms
from .models import ConsultantSession


class ConsultantSessionRequestForm(forms.ModelForm):
    class Meta:
        model = ConsultantSession
        fields = ["topic", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for _, field in self.fields.items():
            field.widget.attrs.update({"class": "form-control"})


from django import forms
from .models import ConsultantSession
from users.models import CustomUser  # adjust if different


class ConsultantSessionAdminUpdateForm(forms.ModelForm):

    class Meta:
        model = ConsultantSession
        fields = ["consultant", "scheduled_at", "duration_minutes", "meeting_link", "status"]

        widgets = {
            "consultant": forms.Select(attrs={"class": "form-select"}),
            "scheduled_at": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-control", "min": 15, "max": 120}),
            "meeting_link": forms.URLInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ✅ Only show consultants
        self.fields["consultant"].queryset = CustomUser.objects.filter(role="consultant")

        # optional: show display_name instead of username
        self.fields["consultant"].label_from_instance = lambda obj: (
            obj.display_name or obj.username
        )

from django import forms
from .models import ConsultantSession

class ConsultantSessionConsultantUpdateForm(forms.ModelForm):
    report = forms.CharField(
        widget=forms.Textarea(attrs={'rows':4, 'placeholder':'Write session report here...'}),
        required=True,
        label="Session Report"
    )

    class Meta:
        model = ConsultantSession
        fields = ['report']
