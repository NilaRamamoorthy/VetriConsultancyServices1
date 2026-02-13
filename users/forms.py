from django import forms
from django.contrib.auth import authenticate
from .models import CustomUser

# ----------------------
# Signup form (Email-based)
# ----------------------
from django import forms
from .models import CustomUser

# ----------------------
# Signup form (Email login, Display Name required)
# ----------------------
class SignupForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")

    class Meta:
        model = CustomUser
        fields = ["display_name", "email", "role"]

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password1") != cleaned.get("password2"):
            raise forms.ValidationError("Passwords do not match.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)

        # ----------------------
        # Auto-generate INTERNAL username
        # ----------------------
        base_username = user.email.split("@")[0]
        username = base_username
        counter = 1
        while CustomUser.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        user.username = username
        user.set_password(self.cleaned_data["password1"])

        if commit:
            user.save()
        return user

# ----------------------
# Login form
# ----------------------
class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")

        try:
            user_obj = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            raise forms.ValidationError("Invalid email or password.")

        user = authenticate(username=user_obj.username, password=password)
        if user is None:
            raise forms.ValidationError("Invalid email or password.")

        cleaned["user"] = user
        return cleaned


from django import forms
from .models import CandidateProfile, ConsultantProfile, CustomUser

# ----------------------
# Candidate Profile Form
# ----------------------
class CandidateProfileForm(forms.ModelForm):
    class Meta:
        model = CandidateProfile
        fields = ["phone", "location", "experience", "resume"]
        widgets = {
            "skills": forms.Textarea(attrs={"rows": 3, "placeholder": "e.g. Python, Django, SQL"}),
        }
     # ----------------------
    # Resume validation: type + size (5MB)
    # ----------------------
    def clean_resume(self):
        resume = self.cleaned_data.get("resume")

        # If user didn't upload/replace resume, no validation needed
        if not resume:
            return resume

        # Size limit: 5MB
        max_size = 5 * 1024 * 1024
        if resume.size > max_size:
            raise forms.ValidationError("Resume file size must be 5MB or less.")

        # Allowed extensions
        allowed_ext = [".pdf", ".doc", ".docx"]
        name = resume.name.lower()

        if not any(name.endswith(ext) for ext in allowed_ext):
            raise forms.ValidationError("Only PDF, DOC, or DOCX files are allowed.")

        return resume

# ----------------------
# Consultant Profile Form
# ----------------------
class ConsultantProfileForm(forms.ModelForm):
    class Meta:
        model = ConsultantProfile
        fields = ["expertise"]


# ----------------------
# User display name + profile image form
# ----------------------
class UserBasicForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ["display_name", "profile_image"]


