from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.contrib.auth import get_user_model
from applications.models import JobApplication
from meetings.models import Meeting, MockInterview
from meetings.forms import (
    MeetingScheduleForm,
    MockInterviewRequestForm,
    MockInterviewAdminUpdateForm
)
from subscriptions.models import UserSubscription
from notifications.utils import create_notification
from notifications.models import Notification
from meetings.utils import mock_interviews_used_this_month


# ----------------------
# Helpers
# ----------------------
def is_admin(user):
    return user.is_authenticated and user.is_staff


def is_pro_plus(user):
    sub = UserSubscription.objects.filter(user=user).select_related("plan").first()
    return bool(sub and sub.plan and sub.plan.name == "pro_plus")


def notify(user, title, message, url=""):
    Notification.objects.create(user=user, title=title, message=message, url=url, notif_type="general")


# ----------------------
# Admin: Shortlisted Queue
# ----------------------
@login_required
@user_passes_test(is_admin)
def shortlisted_queue(request):
    apps = JobApplication.objects.filter(status="shortlisted").select_related("job", "candidate", "job__posted_by")
    return render(request, "meetings/shortlisted_queue.html", {"apps": apps})


# ----------------------
# Admin: Schedule Meeting
# ----------------------
@login_required
@user_passes_test(is_admin)
def schedule_meeting(request, app_id):
    app = get_object_or_404(JobApplication, id=app_id)

    if request.method != "POST":
        return redirect("admin_panel:applicants")

    scheduled_at_raw = request.POST.get("scheduled_at")
    duration_raw = request.POST.get("duration") or "30"
    meeting_link = (request.POST.get("meeting_link") or "").strip()

    # Validate datetime
    scheduled_at = parse_datetime(scheduled_at_raw)
    if not scheduled_at:
        messages.error(request, "Invalid meeting date/time.")
        return redirect("admin_panel:applicants")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)

    # Validate duration
    try:
        duration = int(duration_raw)
    except ValueError:
        duration = 30

    if not meeting_link:
        messages.error(request, "Meeting link is required.")
        return redirect("admin_panel:applicants")

    # Create or update meeting
    meeting, created = Meeting.objects.get_or_create(
        application=app,
        defaults={
            "scheduled_at": scheduled_at,
            "duration_minutes": duration,
            "meeting_link": meeting_link,
            "scheduled_by": request.user,
            "status": "scheduled",
        }
    )

    if not created:
        meeting.scheduled_at = scheduled_at
        meeting.duration_minutes = duration
        meeting.meeting_link = meeting_link
        meeting.scheduled_by = request.user
        meeting.status = "scheduled"
        meeting.save()

    # Update application status
    if app.status != "meeting_scheduled":
        app.status = "meeting_scheduled"
        app.save(update_fields=["status"])

    # Notify candidate
    create_notification(
        user=app.candidate,
        message=f"Interview scheduled for '{app.job.title}' on {scheduled_at.strftime('%d %b %Y, %I:%M %p')}.",
        link="/meetings/my/"
    )

    # Notify consultant
    if app.job.posted_by:
        create_notification(
            user=app.job.posted_by,
            message=f"Interview scheduled for candidate '{app.candidate.display_name or app.candidate.username}'.",
            link="/applications/consultant/"
        )

    messages.success(request, "Meeting scheduled successfully.")
    return redirect("admin_panel:meetings_dashboard")


# ----------------------
# Candidate: My Meetings
# ----------------------
@login_required
def my_meetings(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")
    meetings = Meeting.objects.filter(application__candidate=request.user).select_related("application", "application__job")
    return render(request, "meetings/my_meetings.html", {"meetings": meetings})


# ----------------------
# Consultant: Meetings for My Jobs
# ----------------------
@login_required
def consultant_meetings(request):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")
    meetings = Meeting.objects.filter(application__job__posted_by=request.user).select_related(
        "application", "application__candidate", "application__job"
    )
    return render(request, "meetings/consultant_meetings.html", {"meetings": meetings})


# ----------------------
# Consultant: Submit Meeting Report
# ----------------------
@login_required
def submit_meeting_report(request, meeting_id):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")

    meeting = get_object_or_404(
        Meeting.objects.select_related("application", "application__job", "application__candidate"),
        id=meeting_id,
        application__job__posted_by=request.user
    )

    if meeting.status != "scheduled":
        messages.error(request, "You can submit report only for scheduled meetings.")
        return redirect("meetings:consultant_meetings")

    if request.method == "POST":
        report = (request.POST.get("consultant_report") or "").strip()
        recommendation = (request.POST.get("consultant_recommendation") or "hold").strip()
        if not report:
            messages.error(request, "Report cannot be empty.")
            return redirect("meetings:submit_meeting_report", meeting_id=meeting.id)

        if recommendation not in ["hold", "select", "reject"]:
            recommendation = "hold"

        meeting.consultant_report = report
        meeting.consultant_recommendation = recommendation
        meeting.reported_by = request.user
        meeting.reported_at = timezone.now()
        meeting.status = "completed"
        meeting.save()

        messages.success(request, "Report submitted. Admin will review and finalize decision.")
        return redirect("meetings:consultant_meetings")

    return render(request, "meetings/submit_meeting_report.html", {"meeting": meeting})


# ----------------------
# Candidate: My Mock Interviews
# ----------------------
@login_required
def my_mock_interviews(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")
    if not is_pro_plus(request.user):
        messages.error(request, "Mock Interviews are available only for Pro Plus users.")
        return redirect("subscriptions:plans")

    used = mock_interviews_used_this_month(request.user)
    limit = 4
    interviews = MockInterview.objects.filter(candidate=request.user).order_by("-created_at")

    return render(request, "meetings/my_mock_interviews.html", {
        "interviews": interviews,
        "used": used,
        "limit": limit,
        "remaining": max(0, limit - used),
    })


# ----------------------
# Candidate: Request Mock Interview (quota enforced)
# ----------------------
@login_required
def request_mock_interview(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")
    if not is_pro_plus(request.user):
        messages.error(request, "Upgrade to Pro Plus to request mock interviews.")
        return redirect("subscriptions:plans")

    used = mock_interviews_used_this_month(request.user)
    limit = 4
    if used >= limit:
        messages.error(request, f"You have used all {limit} mock interviews for this month.")
        return redirect("meetings:my_mock_interviews")

    if request.method == "POST":
        form = MockInterviewRequestForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.candidate = request.user
            obj.status = "requested"
            obj.save()

           
            User = get_user_model()

            # Notify all staff
        for admin_user in User.objects.filter(is_staff=True):
            notify(
               admin_user,
               title="New Mock Interview Request",
                message=f"{request.user.display_name or request.user.username} requested a mock interview.",
                url="/meetings/admin/mock/",
            )


            messages.success(request, "Mock interview requested. Admin will schedule it soon.")
            return redirect("meetings:my_mock_interviews")
    else:
        form = MockInterviewRequestForm()

    return render(request, "meetings/request_mock_interview.html", {"form": form})


# ----------------------
# Admin: List All Mock Interviews
# ----------------------
@user_passes_test(is_admin)
def admin_mock_interviews(request):
    interviews = MockInterview.objects.select_related("candidate").order_by("-created_at")
    return render(request, "meetings/admin_mock_interviews.html", {"interviews": interviews})


# ----------------------
# Admin: Update / Schedule Mock Interview
# ----------------------
@user_passes_test(is_admin)
def admin_update_mock_interview(request, pk):
    interview = get_object_or_404(MockInterview, pk=pk)

    if request.method == "POST":
        form = MockInterviewAdminUpdateForm(request.POST, request.FILES, instance=interview)
        if form.is_valid():
            obj = form.save(commit=False)
            prev_status = interview.status

            # Auto-status logic
            if obj.scheduled_at and obj.meeting_link and obj.status in ["requested", "scheduled"]:
                obj.status = "scheduled"
            if obj.feedback_report and obj.status == "scheduled":
                obj.status = "completed"

            obj.save()

            # Notify candidate if status changed
            if prev_status != obj.status:
                if obj.status == "scheduled":
                    when = obj.scheduled_at.strftime("%d %b %Y, %I:%M %p") if obj.scheduled_at else ""
                    create_notification(
                        user=obj.candidate,
                        message=f"Mock interview scheduled on {when}.",
                        link="/meetings/mock/"
                    )
                elif obj.status == "completed":
                    create_notification(
                        user=obj.candidate,
                        message="Mock interview completed. Feedback is available.",
                        link="/meetings/mock/"
                    )
                elif obj.status == "cancelled":
                    create_notification(
                        user=obj.candidate,
                        message="Your mock interview was cancelled by admin.",
                        link="/meetings/mock/"
                    )

            messages.success(request, "Mock interview updated.")
            return redirect("meetings:admin_mock_interviews")
    else:
        form = MockInterviewAdminUpdateForm(instance=interview)

    return render(request, "meetings/admin_update_mock_interview.html", {"form": form, "interview": interview})

