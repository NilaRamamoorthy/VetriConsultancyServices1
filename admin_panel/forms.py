from django import forms
from courses.models import Course

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'description', 'duration_weeks', 'price', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

from django import forms
from courses.models import Course, Enrollment, Certificate

class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ['progress_percent', 'is_completed', 'payment_status']
        widgets = {
            'progress_percent': forms.NumberInput(attrs={'min':0, 'max':100}),
        }

class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = ['certificate_file']
