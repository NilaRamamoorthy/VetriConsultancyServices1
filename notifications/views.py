from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages

from .models import Notification


# ----------------------
# List all notifications page
# ----------------------
@login_required
def notifications_list(request):
    qs = Notification.objects.filter(user=request.user)
    return render(request, "notifications/notifications_list.html", {"notifications": qs})


# ----------------------
# Click a notification: mark read + redirect
# ----------------------
@login_required
def open_notification(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.is_read = True
    notif.save(update_fields=["is_read"])

    if notif.url:
        return redirect(notif.url)

    messages.info(request, "No link attached to this notification.")
    return redirect("notifications:list")


# ----------------------
# Mark all as read
# ----------------------
@login_required
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect(request.GET.get("next", "notifications:list"))
