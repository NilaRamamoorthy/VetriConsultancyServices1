from django.utils import timezone
from subscriptions.models import UserSubscription
from .models import ConsultantSession


def get_candidate_plan_name(user):
    sub = UserSubscription.objects.filter(user=user).select_related("plan").first()
    if not sub or not sub.plan:
        return "free"
    return sub.plan.name  # free / pro / pro_plus


def consultant_sessions_limit(user):
    plan_name = get_candidate_plan_name(user)
    if plan_name == "pro":
        return 1
    if plan_name == "pro_plus":
        return 4
    return 0  # free


def consultant_sessions_used_this_month(user):
    start = ConsultantSession.month_start(timezone.now())
    return ConsultantSession.objects.filter(candidate=user, created_at__gte=start).count()


def can_request_consultant_session(user):
    limit = consultant_sessions_limit(user)
    if limit == 0:
        return False, 0, 0, 0
    used = consultant_sessions_used_this_month(user)
    remaining = max(0, limit - used)
    return used < limit, used, limit, remaining


def sla_type_for_user(user):
    plan_name = get_candidate_plan_name(user)
    return "2h" if plan_name == "pro_plus" else "4h"


def sla_deadline_from_now(sla_type):
    now = timezone.now()
    if sla_type == "2h":
        return now + timezone.timedelta(hours=2)
    return now + timezone.timedelta(hours=4)
