# notifications/context_processors.py
from .models import Notification

def notifications_dropdown(request):
    if not request.user.is_authenticated:
        return {}

    latest = Notification.objects.filter(user=request.user).order_by("-created_at")[:8]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return {
        "notif_latest": latest,
        "notif_unread_count": unread_count
    }
