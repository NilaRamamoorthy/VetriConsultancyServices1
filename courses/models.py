from django.db import models
from django.conf import settings


# ----------------------
# VTS Course Model
# ----------------------
class Course(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_weeks = models.PositiveIntegerField(default=4)
    price = models.PositiveIntegerField(default=0)  # INR
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


# ----------------------
# Course Enrollment
# ----------------------
class Enrollment(models.Model):
    ENROLLMENT_TYPE = (
        ("free_quota", "Free Quota"),
        ("paid", "Paid"),
    )

    PAYMENT_STATUS = (
        ("pending", "Pending"),
        ("paid", "Paid"),
    )

    candidate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)

    enrolled_at = models.DateTimeField(auto_now_add=True)
    progress_percent = models.PositiveIntegerField(default=0)
    is_completed = models.BooleanField(default=False)

    # ----------------------
    # Payment + lifetime free quota tracking
    # ----------------------
    enrollment_type = models.CharField(max_length=20, choices=ENROLLMENT_TYPE, default="paid")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default="pending")
    paid_amount = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("candidate", "course")
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.candidate.username} -> {self.course.title}"


# ----------------------
# Certificate (admin uploads file)
# ----------------------
class Certificate(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name="certificate")
    certificate_file = models.FileField(upload_to="certificates/", blank=True, null=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Certificate - {self.enrollment.candidate.username}"
