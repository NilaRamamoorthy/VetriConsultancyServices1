# resume_optimizer/models.py

from django.db import models
from django.conf import settings

class ResumeOptimization(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    original_resume = models.FileField(upload_to="resume_optimizations/original/")
    optimized_text = models.TextField(blank=True)  # Store plain text suggestions for now
    score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
