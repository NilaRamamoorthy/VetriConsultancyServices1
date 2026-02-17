from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from notifications.utils import create_notification
from users.models import CustomUser

from .models import ConsultantSession
from .forms import ConsultantSessionRequestForm, ConsultantSessionAdminUpdateForm, ConsultantSessionConsultantUpdateForm
from .utils import (
    can_request_consultant_session,
    consultant_sessions_used_this_month,
    consultant_sessions_limit,
    sla_type_for_user,
    sla_deadline_from_now,
)


def is_admin(user):
    return user.is_authenticated and user.is_staff


# ----------------------
# Candidate: list my sessions
# ----------------------
@login_required
def my_consultant_sessions(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    used = consultant_sessions_used_this_month(request.user)
    limit = consultant_sessions_limit(request.user)
    remaining = max(0, limit - used)

    sessions = ConsultantSession.objects.filter(candidate=request.user).select_related("consultant").order_by("-created_at")

    return render(request, "consultant_sessions/my_sessions.html", {
        "sessions": sessions,
        "used": used,
        "limit": limit,
        "remaining": remaining,
    })


# ----------------------
# Candidate: request session (quota enforced)
# ----------------------
@login_required
def request_consultant_session(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    allowed, used, limit, remaining = can_request_consultant_session(request.user)
    if not allowed:
        messages.error(request, "Upgrade to Pro / Pro Plus to request consultant sessions.")
        return redirect("subscriptions:plans")

    if request.method == "POST":
        form = ConsultantSessionRequestForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.candidate = request.user

            obj.sla_type = sla_type_for_user(request.user)
            obj.sla_deadline = sla_deadline_from_now(obj.sla_type)

            obj.status = "requested"
            obj.save()

            # Notify admins
            admins = CustomUser.objects.filter(is_staff=True)
            for a in admins:
                create_notification(
                    user=a,
                    message=f"New consultant session request from {request.user.display_name or request.user.username}.",
                    link="/admin-panel/consultant-sessions/"
                )

            messages.success(request, "Request submitted. Admin will assign a consultant and schedule it.")
            return redirect("consultant_sessions:my_sessions")
    else:
        form = ConsultantSessionRequestForm()

    return render(request, "consultant_sessions/request_session.html", {
        "form": form,
        "used": used,
        "limit": limit,
        "remaining": remaining,
    })


# ----------------------
# Admin: list all requests
# ----------------------
@user_passes_test(is_admin)
def admin_sessions_list(request):
    sessions = ConsultantSession.objects.select_related("candidate", "consultant").order_by("-created_at")
    return render(request, "consultant_sessions/admin_sessions_list.html", {"sessions": sessions})


# ----------------------
# Admin: update/schedule
# ----------------------
@user_passes_test(is_admin)
def admin_update_session(request, pk):
    session = get_object_or_404(ConsultantSession, pk=pk)
    prev_status = session.status

    if request.method == "POST":
        form = ConsultantSessionAdminUpdateForm(request.POST, instance=session)
        if form.is_valid():
            obj = form.save(commit=False)

            # auto scheduled if date+link are set
            if obj.scheduled_at and obj.meeting_link and obj.status == "requested":
                obj.status = "scheduled"

            obj.save()

            # Notify candidate/consultant when status changes
            if prev_status != obj.status:
                if obj.status == "scheduled":
                    when = obj.scheduled_at.strftime("%d %b %Y, %I:%M %p") if obj.scheduled_at else ""
                    create_notification(
                        user=obj.candidate,
                        message=f"Consultant session scheduled on {when}.",
                        link="/consultant-sessions/mine/"
                    )
                    if obj.consultant:
                        create_notification(
                            user=obj.consultant,
                            message=f"New session scheduled with candidate {obj.candidate.display_name or obj.candidate.username}.",
                            link="/consultant-sessions/consultant/"
                        )

                elif obj.status == "completed":
                    create_notification(
                        user=obj.candidate,
                        message="Consultant session marked completed by admin.",
                        link="/consultant-sessions/mine/"
                    )

                elif obj.status == "cancelled":
                    create_notification(
                        user=obj.candidate,
                        message="Your consultant session was cancelled by admin.",
                        link="/consultant-sessions/mine/"
                    )

            messages.success(request, "Consultant session updated.")
            return redirect("consultant_sessions:admin_list")
    else:
        form = ConsultantSessionAdminUpdateForm(instance=session)

    return render(request, "consultant_sessions/admin_update_session.html", {
        "form": form,
        "session": session
    })


# ----------------------
# Consultant: see my scheduled sessions
# ----------------------
@login_required
def consultant_sessions(request):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")

    sessions = ConsultantSession.objects.filter(
        consultant=request.user
    ).select_related("candidate").order_by("-scheduled_at", "-created_at")

    return render(request, "consultant_sessions/consultant_sessions.html", {"sessions": sessions})


# ----------------------
# Consultant: mark session completed & send report
# ----------------------
@login_required
def consultant_complete_session(request, pk):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")

    session = get_object_or_404(ConsultantSession, pk=pk, consultant=request.user)

    if request.method == "POST":
        form = ConsultantSessionConsultantUpdateForm(request.POST, instance=session)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.status = "completed"
            obj.completed_at = timezone.now()
            obj.save()

            # Notify admin
            admins = CustomUser.objects.filter(is_staff=True)
            for a in admins:
                create_notification(
                    user=a,
                    message=f"Consultant session report submitted by {request.user.display_name or request.user.username} for candidate {obj.candidate.display_name or obj.candidate.username}.",
                    link="/admin-panel/consultant-sessions/"
                )

            # Notify candidate
            create_notification(
                user=obj.candidate,
                message="Your consultant session has been completed by the consultant. Admin will finalize.",
                link="/consultant-sessions/mine/"
            )

            messages.success(request, "Session marked completed and report submitted.")
            return redirect("consultant_sessions:consultant_sessions")
    else:
        form = ConsultantSessionConsultantUpdateForm(instance=session)

    return render(request, "consultant_sessions/consultant_complete_session.html", {
        "form": form,
        "session": session
    })
