from subscriptions.utils import get_user_plan
from .models import Enrollment


# ----------------------
# Access control: only Pro / Pro Plus can view catalog
# ----------------------
def can_view_courses(user):
    plan = get_user_plan(user)
    if not plan:
        return False
    return plan.name in ["pro", "pro_plus"]


# ----------------------
# Pro Plus: lifetime free quota check
# ----------------------
def pro_plus_free_quota_available(user):
    return not Enrollment.objects.filter(candidate=user, enrollment_type="free_quota").exists()
