from django.db import models
from django.conf import settings
from datetime import date


class Plan(models.Model):
    PLAN_CHOICES = (
        ('free', 'Free'),
        ('pro', 'Pro'),
        ('pro_plus', 'Pro Plus'),
    )

    name = models.CharField(max_length=20, choices=PLAN_CHOICES, unique=True)
    price_monthly = models.PositiveIntegerField(default=0)
    price_yearly = models.PositiveIntegerField(default=0)

    max_applications = models.PositiveIntegerField(default=0)
    max_chatbot_queries = models.PositiveIntegerField(null=True, blank=True)
    max_resume_optimizations = models.PositiveIntegerField(default=0)
    max_mock_interviews = models.PositiveIntegerField(default=0)
    consultant_sessions_per_month = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.get_name_display()


from django.db import models
from django.contrib.auth import get_user_model
from datetime import date

User = get_user_model()


class UserSubscription(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    plan = models.ForeignKey("Plan", on_delete=models.SET_NULL, null=True)

    billing_cycle = models.CharField(max_length=20, default="none")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    # Monthly usage tracking
    applications_used = models.IntegerField(default=0)
    consultant_sessions_used = models.IntegerField(default=0)
    mock_interviews_used = models.IntegerField(default=0)
    chatbot_queries_used = models.IntegerField(default=0)
    resume_optimizations_used = models.IntegerField(default=0)

    last_reset_date = models.DateField(default=date.today)

    def reset_monthly_usage(self):
        """
        Reset usage when month changes (simple + safe).
        """
        today = date.today()

        if (
            not self.last_reset_date
            or self.last_reset_date.month != today.month
            or self.last_reset_date.year != today.year
        ):
            self.applications_used = 0
            self.consultant_sessions_used = 0
            self.mock_interviews_used = 0
            self.chatbot_queries_used = 0
            self.resume_optimizations_used = 0
            self.last_reset_date = today
            self.save(update_fields=[
                "applications_used",
                "consultant_sessions_used",
                "mock_interviews_used",
                "chatbot_queries_used",
                "resume_optimizations_used",
                "last_reset_date"
            ])

    def __str__(self):
        return f"{self.user.username} - {self.plan}"
