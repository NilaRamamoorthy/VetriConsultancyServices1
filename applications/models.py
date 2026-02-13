from django.db import models
from django.utils import timezone
from users.models import CustomUser
from jobs.models import Job


# ----------------------
# Job Application Model
# ----------------------
class JobApplication(models.Model):
    STATUS_CHOICES = (
    ("applied", "Applied"),
    ("shortlisted", "Shortlisted"),
    ("meeting_scheduled", "Meeting Scheduled"),
    ("rejected", "Rejected"),
    ("selected", "Selected"),
    )


    candidate = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="applied")
    applied_at = models.DateTimeField(auto_now_add=True)

    # ----------------------
    # Resume snapshot sent for THIS application
    # ----------------------
    resume_file = models.FileField(upload_to="application_resumes/", blank=True, null=True)

    # ----------------------
    # Optional cover note for this job
    # ----------------------
    cover_note = models.TextField(blank=True)

    class Meta:
        unique_together = ("candidate", "job")
        ordering = ["-applied_at"]

    def __str__(self):
        return f"{self.candidate.display_name} -> {self.job.title}"
