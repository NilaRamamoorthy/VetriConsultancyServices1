from django.db import models
from django.conf import settings
from django.utils import timezone


class ConsultantSession(models.Model):
    STATUS_CHOICES = (
        ("requested", "Requested"),
        ("scheduled", "Scheduled"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )

    SLA_CHOICES = (
        ("4h", "4 Hours"),
        ("2h", "2 Hours"),
    )

    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="consultant_session_requests"
    )

    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_consultant_sessions"
    )

    topic = models.CharField(max_length=200)
    notes = models.TextField(blank=True)

    scheduled_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    meeting_link = models.URLField(blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="requested")

    # SLA fields (simple)
    sla_type = models.CharField(max_length=10, choices=SLA_CHOICES, default="4h")
    sla_deadline = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Session({self.candidate.username}) - {self.status}"

    @staticmethod
    def month_start(dt=None):
        dt = dt or timezone.now()
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
