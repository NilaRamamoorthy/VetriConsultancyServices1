from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings

# ----------------------
# Custom User Model
# ----------------------
class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ("candidate", "Candidate"),
        ("consultant", "Consultant"),
    )

    # ----------------------
    # User Role (Candidate / Consultant)
    # ----------------------
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    # ----------------------
    # Profile Image
    # ----------------------
    profile_image = models.ImageField(
        upload_to="profile_images/",
        blank=True,
        null=True
    )

    # ----------------------
    # Email + Display name
    # ----------------------
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=150, default="")

    def __str__(self):
        return f"{self.username} - {self.role}"

    # ----------------------
    # Get current subscription plan name (Free/Pro/Pro Plus)
    # ----------------------
    @property
    def subscription_name(self):
        if hasattr(self, "usersubscription") and self.usersubscription.plan:
            return self.usersubscription.plan.get_name_display()
        return "Free"

# ----------------------
# Candidate Profile
# ----------------------

class CandidateProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    phone = models.CharField(max_length=15, blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    experience = models.CharField(max_length=50, blank=True, null=True)

    # comma-separated for now (later make Skill model)
    skills = models.JSONField(default=list, blank=True)

    preferred_locations = models.JSONField(default=list, blank=True)

    # ----------------------
    # Resume (optional now)
    # ----------------------
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)

    def __str__(self):
        return f"Candidate Profile - {self.user.display_name}"

    # ----------------------
    # Profile completeness %
    # ----------------------
    def profile_completeness(self):
        fields = [
            self.user.display_name,
            self.phone,
            self.location,
            self.experience,
            self.skills,
            self.preferred_locations,
            self.resume,
        ]
        filled = sum(1 for f in fields if f)
        total = len(fields)
        return int((filled / total) * 100)


# ----------------------
# Consultant Profile
# ----------------------
class ConsultantProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    expertise = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return f"Consultant Profile - {self.user.display_name}"
