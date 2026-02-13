from django.db import models
from django.conf import settings


class Notification(models.Model):

    TYPE_CHOICES = (
        ("recommended_job", "Recommended Job"),
        ("new_applicant", "New Applicant"),
        ("meeting_update", "Meeting Update"),
        ("course_update", "Course Update"),
        ("subscription", "Subscription"),
        ("general", "General"),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")

    notif_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="general")
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)

    # ----------------------
    # Where to redirect when clicked
    # ----------------------
    url = models.CharField(max_length=400, blank=True)

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.title}"
