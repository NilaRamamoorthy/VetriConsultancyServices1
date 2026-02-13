from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db import IntegrityError
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.views.decorators.http import require_POST
from django.urls import reverse
from jobs.models import Job
from subscriptions.models import UserSubscription
from notifications.models import Notification  # ✅ NEW
from .forms import JobApplyForm
from .models import JobApplication
from .utils import applications_used_this_month

# ----------------------
# Candidate: Apply to a job (Apply page + quota + notification)
# ----------------------
@login_required
def apply_to_job(request, job_id):
    if request.user.role != "candidate":
        messages.error(request, "Only candidates can apply for jobs.")
        return redirect("dashboard_redirect")

    job = get_object_or_404(Job, id=job_id)

    # ----------------------
    # Check monthly quota
    # ----------------------
    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()

    limit = 20  # fallback Free
    if sub and sub.plan:
        limit = sub.plan.max_applications  # 0 = unlimited

    used = applications_used_this_month(request.user)

    if limit != 0 and used >= limit:
        messages.error(request, f"Monthly application limit reached ({used}/{limit}). Upgrade to apply more.")
        return redirect("jobs:job_detail", job_id=job.id)

    # ----------------------
    # Prevent duplicate apply
    # ----------------------
    if JobApplication.objects.filter(candidate=request.user, job=job).exists():
        messages.info(request, "You already applied for this job.")
        return redirect("applications:my_applications")

    # ----------------------
    # Prefill: use candidate profile resume if exists
    # ----------------------
    profile_resume = None
    if hasattr(request.user, "candidateprofile"):
        profile_resume = getattr(request.user.candidateprofile, "resume", None)

    if request.method == "POST":
        form = JobApplyForm(request.POST, request.FILES)

        if form.is_valid():
            app = form.save(commit=False)
            app.candidate = request.user
            app.job = job

            # ----------------------
            # If user did not upload resume now, use profile resume
            # ----------------------
            if not app.resume_file and profile_resume:
                app.resume_file = profile_resume

            try:
                app.save()
                messages.success(request, "Application submitted successfully!")

                # ----------------------
                # Notify consultant
                # ----------------------
                if job.posted_by:
                    Notification.objects.create(
                        user=job.posted_by,
                        notif_type="new_applicant",
                        title="New applicant for your job",
                        message=f"{request.user.display_name or request.user.username} applied to {job.title}",
                        url=reverse("applications:consultant_applicants") + f"?job={job.id}",
                    )

                return redirect("applications:my_applications")

            except IntegrityError:
                messages.info(request, "You already applied for this job.")
                return redirect("applications:my_applications")

    else:
        form = JobApplyForm()

    return render(request, "applications/apply_job.html", {
        "job": job,
        "form": form,
        "profile_resume": profile_resume,
        "used": used,
        "limit": limit,
    })


# ----------------------
# Candidate: My Applications list
# ----------------------
@login_required
def my_applications(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    apps = JobApplication.objects.filter(candidate=request.user).select_related("job")

    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()

    # Fallback: Free
    limit = 20
    if sub and sub.plan:
        limit = sub.plan.max_applications  # 0 = unlimited

    used = applications_used_this_month(request.user)

    return render(request, "applications/my_applications.html", {
        "apps": apps,
        "used": used,
        "limit": limit,  # 0 => unlimited
    })


# ----------------------
# Consultant: Applicants for my jobs (with filter + stats)
# ----------------------
@login_required
def consultant_applicants(request):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")

    # ----------------------
    # Get job filter (optional)
    # ----------------------
    job_id = request.GET.get("job")

    # ----------------------
    # Consultant's jobs (for dropdown filter)
    # ----------------------
    my_jobs = Job.objects.filter(
        posted_by=request.user
    ).order_by("-created_at")

    # ----------------------
    # Base queryset
    # ----------------------
    apps = JobApplication.objects.filter(
    job__posted_by=request.user
    ).select_related("job", "candidate", "meeting")

    # ----------------------
    # Apply job filter
    # ----------------------
    if job_id:
        apps = apps.filter(job_id=job_id)

    # ----------------------
    # Status statistics
    # ----------------------
    stats_qs = apps.values("status").annotate(total=Count("id"))
    stats = {item["status"]: item["total"] for item in stats_qs}

    return render(request, "applications/consultant_applicants.html", {
        "apps": apps,
        "my_jobs": my_jobs,
        "selected_job": job_id or "",
        "stats": stats,
    })


# ----------------------
# Consultant: Update application status (shortlist / reject)
# ----------------------
@login_required
@require_POST
def update_application_status(request, app_id):
    if request.user.role != "consultant":
        return redirect("dashboard_redirect")

    app = get_object_or_404(
        JobApplication,
        id=app_id,
        job__posted_by=request.user
    )

    new_status = request.POST.get("status")

    if new_status not in ["shortlisted", "rejected"]:
        messages.error(request, "Invalid status update.")
        return redirect("applications:consultant_applicants")

    app.status = new_status
    app.save()
    
    messages.success(request, f"Candidate marked as {new_status.title()}.")
        # ----------------------
    # Notify candidate about status update
    # ----------------------
    Notification.objects.create(
        user=app.candidate,
        notif_type="general",
        title=f"Application {new_status.title()}",
        message=f"Your application for {app.job.title} was marked as {new_status.title()}",
        url=reverse("applications:my_applications"),
    )

    # ----------------------
    # Preserve job filter after update
    # ----------------------
    job_id = request.GET.get("job") or app.job_id
    return redirect(reverse("applications:consultant_applicants") + f"?job={job_id}")
