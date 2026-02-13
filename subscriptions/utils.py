from django.utils import timezone
from applications.models import JobApplication
from subscriptions.models import UserSubscription


# ----------------------
# Get current user's plan
# ----------------------
def get_user_plan(user):
    sub = UserSubscription.objects.select_related("plan").filter(user=user).first()
    return sub.plan if sub and sub.plan else None


# ----------------------
# Monthly application count (uses applied_at)
# ----------------------
def get_monthly_application_count(user):
    today = timezone.now()
    start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    return JobApplication.objects.filter(
        candidate=user,
        applied_at__gte=start
    ).count()


# ----------------------
# Check if candidate can apply
# ----------------------
def can_apply_to_job(user):
    plan = get_user_plan(user)

    # Default to Free limit (safe fallback)
    max_apps = 20
    if plan:
        max_apps = plan.max_applications

    # 0 = unlimited (Pro Plus)
    if max_apps == 0:
        return True, None, None

    used = get_monthly_application_count(user)
    remaining = max(0, max_apps - used)

    if used >= max_apps:
        return False, used, remaining

    return True, used, remaining
