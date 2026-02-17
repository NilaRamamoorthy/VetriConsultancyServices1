from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect

from django.db.models import Count

from jobs.models import Job
from applications.models import JobApplication
from meetings.models import Meeting
from users.models import CustomUser

from notifications.utils import create_notification


# ----------------------
# Admin guard
# ----------------------
def is_admin(user):
    return user.is_authenticated and user.is_staff


# ----------------------
# Admin Dashboard Home (with stats)
# ----------------------
@user_passes_test(is_admin)
def home(request):
    stats = {
        "total_users": CustomUser.objects.count(),
        "candidates": CustomUser.objects.filter(role="candidate").count(),
        "consultants": CustomUser.objects.filter(role="consultant").count(),
        "jobs": Job.objects.count(),
        "applications": JobApplication.objects.count(),
        "shortlisted": JobApplication.objects.filter(status="shortlisted").count(),
        "meetings": Meeting.objects.count(),
        "meetings_scheduled": Meeting.objects.filter(status="scheduled").count(),
    }

    return render(request, "admin_panel/home.html", {"stats": stats})


# ----------------------
# Placeholder pages (we build later)
# ----------------------
@user_passes_test(is_admin)
def jobs(request):
    return render(request, "admin_panel/jobs.html")


@user_passes_test(is_admin)
def applicants(request):
    from applications.models import JobApplication

    # Show only shortlisted applications without meeting
    apps = JobApplication.objects.filter(
    status="shortlisted",
    meeting__isnull=True
    ).select_related("candidate", "job", "job__posted_by")


    return render(request, "admin_panel/applicants.html", {
        "apps": apps
    })

from meetings.models import Meeting
from django.utils import timezone

from django.contrib import messages
from django.utils.dateparse import parse_datetime

@user_passes_test(is_admin)
def schedule_meeting(request, app_id):
    app = get_object_or_404(JobApplication, id=app_id)

    if request.method != "POST":
        return redirect("admin_panel:applicants")

    scheduled_at_raw = request.POST.get("scheduled_at")
    duration_raw = request.POST.get("duration") or "30"
    meeting_link = (request.POST.get("meeting_link") or "").strip()

    # ----------------------
    # Validate inputs
    # ----------------------
    scheduled_at = parse_datetime(scheduled_at_raw)
    try:
        duration = int(duration_raw)
    except ValueError:
        duration = 30

    if not scheduled_at:
        messages.error(request, "Invalid meeting date/time.")
        return redirect("admin_panel:applicants")

    if not meeting_link:
        messages.error(request, "Meeting link is required.")
        return redirect("admin_panel:applicants")

    # ----------------------
    # Create OR Update (fix UNIQUE constraint)
    # ----------------------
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

    # If already exists, update it (reschedule)
    if not created:
        meeting.scheduled_at = scheduled_at
        meeting.duration_minutes = duration
        meeting.meeting_link = meeting_link
        meeting.scheduled_by = request.user
        meeting.status = "scheduled"
        meeting.save()

    # ----------------------
    # Auto-update application status
    # ----------------------
    app.status = "meeting_scheduled"
    app.save()

    # ----------------------
    # Notify Candidate
    # ----------------------
    create_notification(
        user=app.candidate,
        message=f"Interview scheduled for {app.job.title}.",
        link="/meetings/my/"
    )

    # ----------------------
    # Notify Consultant (job poster)
    # ----------------------
    if app.job.posted_by:
        create_notification(
            user=app.job.posted_by,
            message=f"Interview scheduled for candidate {app.candidate.display_name or app.candidate.username}.",
            link="/applications/consultant/"
        )

    messages.success(request, "Meeting scheduled successfully.")
    return redirect("admin_panel:meetings_dashboard")



@user_passes_test(is_admin)
def meetings(request):
    # Optional: redirect admin sidebar "Meetings" to the real dashboard page
    return redirect("admin_panel:meetings_dashboard")


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from courses.models import Course  # import model from courses app
from .forms import CourseForm

# List all courses
def course_list(request):
    courses = Course.objects.all()
    return render(request, 'admin_panel/course_list.html', {'courses': courses})

# Add new course
def course_create(request):
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Course created successfully!")
            return redirect('admin_panel:courses')
    else:
        form = CourseForm()
    return render(request, 'admin_panel/course_form.html', {'form': form, 'title': 'Add Course'})

# Edit course
def course_edit(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, "Course updated successfully!")
            return redirect('admin_panel:courses')
    else:
        form = CourseForm(instance=course)
    return render(request, 'admin_panel/course_form.html', {'form': form, 'title': 'Edit Course'})

# Delete course
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        course.delete()
        messages.success(request, "Course deleted successfully!")
        return redirect('admin_panel:courses')
    return render(request, 'admin_panel/course_confirm_delete.html', {'course': course})

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from courses.models import Course, Enrollment, Certificate
from .forms import CourseForm, EnrollmentForm, CertificateForm

# ------------------------------
# Enrollment Views
# ------------------------------

def enrollment_list(request):
    enrollments = Enrollment.objects.select_related('candidate', 'course').all()
    return render(request, 'admin_panel/enrollment_list.html', {'enrollments': enrollments})

def enrollment_edit(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == 'POST':
        form = EnrollmentForm(request.POST, instance=enrollment)
        if form.is_valid():
            enrollment = form.save()
            messages.success(request, "Enrollment updated successfully!")

            # If completed, redirect to certificate upload
            if enrollment.is_completed and not hasattr(enrollment, 'certificate'):
                return redirect('admin_panel:certificate_upload', pk=enrollment.pk)

            return redirect('admin_panel:enrollments')
    else:
        form = EnrollmentForm(instance=enrollment)
    return render(request, 'admin_panel/enrollment_form.html', {'form': form, 'enrollment': enrollment})

# ------------------------------
# Certificate Upload
# ------------------------------
def certificate_upload(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    try:
        certificate = enrollment.certificate
    except Certificate.DoesNotExist:
        certificate = None

    if request.method == 'POST':
        form = CertificateForm(request.POST, request.FILES, instance=certificate)
        if form.is_valid():
            cert = form.save(commit=False)
            cert.enrollment = enrollment
            cert.save()

            # ----------------------
            # Create notification for the candidate
            # ----------------------
            courses_url = reverse('courses:my_courses')  # make sure 'my_courses' URL is namespaced under courses
            message = f"Your certificate for {enrollment.course.title} is now available."
            create_notification(user=enrollment.candidate, message=message, link=courses_url)

            messages.success(request, "Certificate uploaded successfully and notification sent!")
            return redirect('admin_panel:enrollments')
    else:
        form = CertificateForm(instance=certificate)

    return render(request, 'admin_panel/certificate_form.html', {'form': form, 'enrollment': enrollment})



# ----------------------
# Admin: View all meetings dashboard
# ----------------------
# ----------------------
# Admin: Meetings list (summary only)
# ----------------------
@user_passes_test(is_admin)
def meetings_dashboard(request):

    meetings = Meeting.objects.select_related(
        "application",
        "application__candidate",
        "application__job"
    ).order_by("-scheduled_at")

    return render(
        request,
        "admin_panel/meetings_dashboard.html",
        {
            "meetings": meetings
        }
    )

# ----------------------
# Admin: Meeting Details Page
# ----------------------
@user_passes_test(is_admin)
def meeting_detail(request, meeting_id):

    meeting = get_object_or_404(
        Meeting.objects.select_related(
            "application",
            "application__candidate",
            "application__job"
        ),
        id=meeting_id
    )

    return render(
        request,
        "admin_panel/meeting_detail.html",
        {
            "meeting": meeting
        }
    )


# ----------------------
# Admin: Update meeting status
# ----------------------
@user_passes_test(is_admin)
def update_meeting_status(request, meeting_id):
    meeting = get_object_or_404(Meeting, id=meeting_id)

    if request.method != "POST":
        return redirect("admin_panel:meetings_dashboard")

    action = request.POST.get("action")

    if action == "complete":
        meeting.status = "completed"
        meeting.save()

        # ----------------------
        # Notify candidate
        # ----------------------
        create_notification(
            user=meeting.application.candidate,
            message=f"Your interview for {meeting.application.job.title} has been completed.",
            link="/meetings/my/"
        )

    elif action == "cancel":
        meeting.status = "cancelled"
        meeting.save()

        create_notification(
            user=meeting.application.candidate,
            message=f"Your interview for {meeting.application.job.title} was cancelled.",
            link="/meetings/my/"
        )

    return redirect("admin_panel:meetings_dashboard")


# ----------------------
# Admin: Final decision (selected/rejected)
# ----------------------
@user_passes_test(is_admin)
def finalize_application(request, meeting_id):

    meeting = get_object_or_404(Meeting, id=meeting_id)
    app = meeting.application

    if request.method != "POST":
        return redirect("admin_panel:meetings_dashboard")

    decision = request.POST.get("decision")

    if decision in ["selected", "rejected"]:

        app.status = decision
        app.save(update_fields=["status"])

        # notify candidate
        if decision == "selected":

            create_notification(
                user=app.candidate,
                message=f"Congratulations! You have been selected for '{app.job.title}'.",
                link="/applications/mine/"
            )

        else:

            create_notification(
                user=app.candidate,
                message=f"You were not selected for '{app.job.title}'.",
                link="/applications/mine/"
            )

    return redirect("admin_panel:meetings_dashboard")


# admin_views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from jobs.models import Job
from jobs.forms import JobForm

# Only allow admin users
def is_admin(user):
    return user.is_superuser or user.role == 'admin'

@user_passes_test(is_admin)
def admin_job_list(request):
    jobs = Job.objects.all().order_by('-created_at')
    return render(request, 'admin_panel/job.html', {'jobs': jobs})

@user_passes_test(is_admin)
def admin_job_create(request):
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_job_list')
    else:
        form = JobForm()
    return render(request, 'admin_panel/job_form.html', {'form': form, 'action': 'Create'})

@user_passes_test(is_admin)
def admin_job_edit(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            return redirect('admin_job_list')
    else:
        form = JobForm(instance=job)
    return render(request, 'admin_panel/job_form.html', {'form': form, 'action': 'Edit'})

@user_passes_test(is_admin)
def admin_job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        job.delete()
        return redirect('admin_job_list')
    return render(request, 'admin_panel/job_confirm_delete.html', {'job': job})
