from django.utils import timezone
from .models import JobApplication

# ----------------------
# Monthly applications count
# ----------------------
def get_month_start():
    now = timezone.now()
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


# ----------------------
# Count applications used in current month
# ----------------------
def applications_used_this_month(user):
    now = timezone.now()
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    return JobApplication.objects.filter(
        candidate=user,
        applied_at__gte=start
    ).count()
