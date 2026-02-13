from django.db import models
from users.models import CustomUser

# ----------------------
# Job Model
# ----------------------
from django.db import models
from users.models import CustomUser

# ----------------------
# Job Model
# ----------------------
class Job(models.Model):
    title = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    location = models.CharField(max_length=120, blank=True, null=True)
    job_type = models.CharField(max_length=50, blank=True, null=True)

    # ----------------------
    # Job description (default to avoid migration issues)
    # ----------------------
    description = models.TextField(default="")
    industry = models.CharField(max_length=120, blank=True, null=True)
    experience_level = models.CharField(max_length=60, blank=True, null=True)
    required_skills = models.TextField(blank=True, null=True)  # comma-separated for now

    posted_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="posted_jobs")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.company_name}"

# ----------------------
# Saved Jobs (Bookmark)
# ----------------------
class SavedJob(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="saved_jobs")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "job")

    def __str__(self):
        return f"{self.user.username} saved {self.job.title}"
