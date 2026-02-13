from django.db import models
from django.conf import settings
from datetime import timedelta, date

class Plan(models.Model):
    PLAN_CHOICES = (
        ('free', 'Free'),
        ('pro', 'Pro'),
        ('pro_plus', 'Pro Plus'),
    )

    name = models.CharField(max_length=20, choices=PLAN_CHOICES, unique=True)
    price_monthly = models.PositiveIntegerField(default=0)
    price_yearly = models.PositiveIntegerField(default=0)
    
    # Job applications
    max_applications = models.PositiveIntegerField(default=0)  # 0 = unlimited

    # AI Chatbot
    max_chatbot_queries = models.PositiveIntegerField(null=True, blank=True)  # None = not included, 0 = unlimited


    max_resume_optimizations = models.PositiveIntegerField(default=0)
    max_mock_interviews = models.PositiveIntegerField(default=0)
    consultant_sessions_per_month = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.get_name_display()




class UserSubscription(models.Model):
    BILLING_CHOICES = (
        ("none", "None"),
        ("monthly", "Monthly"),
        ("yearly", "Yearly"),
    )

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True)
    start_date = models.DateField(auto_now_add=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    # ----------------------
    # Track billing cycle (important for renewals + quota resets later)
    # ----------------------
    billing_cycle = models.CharField(max_length=10, choices=BILLING_CHOICES, default="none")

    def __str__(self):
        return f"{self.user.username} - {self.plan.name if self.plan else 'No Plan'}"

