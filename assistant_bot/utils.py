from django.utils import timezone
from subscriptions.models import UserSubscription
from .models import ChatMessage

def chatbot_quota(user):
    sub = UserSubscription.objects.filter(user=user).select_related("plan").first()
    limit = sub.plan.max_chatbot_queries if sub and sub.plan else None

    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    used = ChatMessage.objects.filter(
        user=user,
        is_bot=False,
        created_at__gte=month_start
    ).count()

    if limit is None:
        remaining = None
    elif limit == 0:
        remaining = 0
    else:
        remaining = max(0, limit - used)

    return {
        "limit": limit,
        "used": used,
        "remaining": remaining,
    }
