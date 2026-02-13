from django import forms
from .models import Job

# ----------------------
# Job Form for Consultant Posting
# ----------------------
class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "company_name", "location", "job_type", "required_skills", "description"]

        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "required_skills": forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. Python, Django, SQL"}),
        }
