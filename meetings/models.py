from django.db import models
from django.conf import settings
from django.utils import timezone
from applications.models import JobApplication


class Meeting(models.Model):

    STATUS_CHOICES = (
        ("scheduled", "Scheduled"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="meeting"
    )

    scheduled_at = models.DateTimeField()

    duration_minutes = models.PositiveIntegerField(default=30)

    meeting_link = models.URLField(blank=True)

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="scheduled"
    )

    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_meetings"
    )

    consultant_report = models.TextField(blank=True)

    consultant_recommendation = models.CharField(
        max_length=20,
        choices=(
            ("hold", "Hold"),
            ("select", "Select"),
            ("reject", "Reject"),
        ),
        default="hold",
    )

    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meeting_reports"
    )

    reported_at = models.DateTimeField(null=True, blank=True)

    # ⭐ NEW FIELD
    admin_decision = models.CharField(
        max_length=20,
        choices=(
            ("pending", "Pending"),
            ("selected", "Selected"),
            ("rejected", "Rejected"),
        ),
        default="pending",
    )

    created_at = models.DateTimeField(auto_now_add=True)

# =========================================================
# Mock Interview (Pro Plus only): candidate requests, admin schedules,
# admin uploads feedback after completion
# =========================================================
class MockInterview(models.Model):

    STATUS_CHOICES = (
        ("requested", "Requested"),
        ("scheduled", "Scheduled"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )

    INTERVIEW_TYPE_CHOICES = (
        ("behavioral", "Behavioral"),
        ("technical", "Technical"),
        ("case", "Case Study"),
        ("hr", "HR / General"),
    )

    # ----------------------
    # Candidate requesting the mock interview
    # ----------------------
    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mock_interviews"
    )

    # ----------------------
    # Mock interview request info
    # ----------------------
    interview_type = models.CharField(max_length=30, choices=INTERVIEW_TYPE_CHOICES)
    target_role = models.CharField(max_length=200)

    # ----------------------
    # Admin schedules these details later
    # ----------------------
    scheduled_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    meeting_link = models.URLField(blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="requested")

    # ----------------------
    # Admin uploads feedback after completion
    # ----------------------
    feedback_report = models.FileField(upload_to="mock_feedback/", blank=True, null=True)
    notes = models.TextField(blank=True)

    # ----------------------
    # Track who scheduled / managed it (Admin)
    # ----------------------
    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_mock_interviews"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"MockInterview - {self.candidate.username} - {self.target_role}"

    # ----------------------
    # Helper: month start (for quota checks)
    # ----------------------
    @staticmethod
    def month_start(dt=None):
        dt = dt or timezone.now()
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

