from .models import Notification


def create_notification(user, message, link=""):
    Notification.objects.create(
        user=user,
        title="Notification",
        message=message,
        notif_type="general",
        url=link
    )
