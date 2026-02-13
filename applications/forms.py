from django import forms
from .models import JobApplication


# ----------------------
# Candidate Apply Form
# ----------------------
class JobApplyForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ["resume_file", "cover_note"]

        widgets = {
            "cover_note": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Optional: add a short message to the consultant..."
            }),
        }

    def clean_resume_file(self):
        f = self.cleaned_data.get("resume_file")
        if not f:
            return f

        # ----------------------
        # Resume upload validation (PDF/DOC/DOCX, 5MB)
        # ----------------------
        allowed = ["application/pdf",
                   "application/msword",
                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

        if hasattr(f, "content_type") and f.content_type not in allowed:
            raise forms.ValidationError("Resume must be PDF, DOC, or DOCX.")

        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Resume must be under 5MB.")

        return f
