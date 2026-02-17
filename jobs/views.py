from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count, Q
from django.urls import reverse

from subscriptions.models import UserSubscription
from subscriptions.utils import get_user_plan
from .models import Job, SavedJob
from applications.models import JobApplication
from applications.utils import applications_used_this_month
from users.models import CandidateProfile
from users.decorators import consultant_required

# ----------------------
# Candidate: Job List with filters + search
# ----------------------
@login_required
def job_list(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    q = (request.GET.get("q") or "").strip()
    location = (request.GET.get("location") or "").strip()
    job_type = (request.GET.get("job_type") or "").strip()
    industry = (request.GET.get("industry") or "").strip()
    experience = (request.GET.get("experience") or "").strip()

    jobs = Job.objects.all().order_by("-created_at")

    # Search
    if q:
        jobs = jobs.filter(
            Q(title__icontains=q) |
            Q(company_name__icontains=q) |
            Q(required_skills__icontains=q) |
            Q(location__icontains=q) |
            Q(industry__icontains=q)
        )

    # Filters
    if location:
        jobs = jobs.filter(location__icontains=location)
    if job_type:
        jobs = jobs.filter(job_type__iexact=job_type)
    if industry:
        jobs = jobs.filter(industry__icontains=industry)
    if experience:
        jobs = jobs.filter(experience_level__icontains=experience)

    # Saved jobs
    saved_job_ids = set(SavedJob.objects.filter(user=request.user).values_list("job_id", flat=True))

    # Dropdown options
    location_options = Job.objects.exclude(location__isnull=True).exclude(location="").values_list("location", flat=True).distinct()
    job_type_options = Job.objects.exclude(job_type__isnull=True).exclude(job_type="").values_list("job_type", flat=True).distinct()
    industry_options = Job.objects.exclude(industry__isnull=True).exclude(industry="").values_list("industry", flat=True).distinct()
    experience_options = Job.objects.exclude(experience_level__isnull=True).exclude(experience_level="").values_list("experience_level", flat=True).distinct()

    return render(request, "jobs/job_list.html", {
        "jobs": jobs,
        "saved_job_ids": saved_job_ids,
        "q": q,
        "location": location,
        "job_type": job_type,
        "industry": industry,
        "experience": experience,
        "location_options": location_options,
        "job_type_options": job_type_options,
        "industry_options": industry_options,
        "experience_options": experience_options,
    })


# ----------------------
# Candidate: Job Detail
# ----------------------
@login_required
def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
    return render(request, "jobs/job_detail.html", {"job": job, "is_saved": is_saved})


# ----------------------
# Candidate: Toggle Save/Unsave Job
# ----------------------
@login_required
def toggle_save_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    obj = SavedJob.objects.filter(user=request.user, job=job)
    if obj.exists():
        obj.delete()
    else:
        SavedJob.objects.create(user=request.user, job=job)
    return redirect("jobs:job_list")


# ----------------------
# Candidate: Apply to Job (Enforce subscription quota)
# ----------------------
@login_required
def apply_job(request, job_id):
    if request.user.role != "candidate":
        messages.error(request, "Only candidates can apply for jobs.")
        return redirect("dashboard_redirect")

    job = get_object_or_404(Job, id=job_id)
    sub = UserSubscription.objects.filter(user=request.user, is_active=True).select_related("plan").first()
    limit = 20  # fallback Free
    if sub and sub.plan:
        limit = sub.plan.max_applications  # 0 = unlimited

    used = applications_used_this_month(request.user)

    if limit != 0 and used >= limit:
        messages.error(request, f"You have reached your monthly application limit ({used}/{limit}). Upgrade to apply more.")
        return redirect("jobs:job_detail", job_id=job.id)

    # Prevent duplicate application
    if JobApplication.objects.filter(candidate=request.user, job=job).exists():
        messages.info(request, "You already applied to this job.")
        return redirect("applications:my_applications")

    return redirect("applications:apply_to_job", job_id=job.id)


# ----------------------
# Candidate: Saved Jobs List
# ----------------------
@login_required
def saved_jobs(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    saved = SavedJob.objects.filter(user=request.user).select_related("job").order_by("-created_at")
    return render(request, "jobs/saved_jobs.html", {"saved_jobs": saved})


# ----------------------
# Consultant: My Jobs List
# ----------------------
@consultant_required
def consultant_jobs(request):
    jobs = Job.objects.filter(posted_by=request.user).order_by("-created_at")
    return render(request, "jobs/consultant_jobs.html", {"jobs": jobs})


# ----------------------
# Consultant: Create Job
# ----------------------
@consultant_required
def job_create(request):
    from .forms import JobForm

    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.posted_by = request.user
            job.save()
            return redirect("jobs:consultant_jobs")
    else:
        form = JobForm()

    return render(request, "jobs/job_form.html", {"form": form, "page_title": "Post a Job"})


# ----------------------
# Consultant: Edit Job
# ----------------------
@consultant_required
def job_edit(request, job_id):
    from .forms import JobForm
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            return redirect("jobs:consultant_jobs")
    else:
        form = JobForm(instance=job)

    return render(request, "jobs/job_form.html", {"form": form, "page_title": "Edit Job"})


# ----------------------
# Consultant: Delete Job
# ----------------------
@consultant_required
def job_delete(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)

    if request.method == "POST":
        job.delete()
        return redirect("jobs:consultant_jobs")

    return render(request, "jobs/job_delete.html", {"job": job})


# ----------------------
# Candidate: Recommended Jobs
# ----------------------
@login_required
def recommended_jobs(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    profile = get_object_or_404(CandidateProfile, user=request.user)
    skills_list = [s.strip().lower() for s in (profile.skills or []) if s.strip()]
    unique_skills = list(dict.fromkeys(skills_list))

    pref_locs = [l.strip().lower() for l in (getattr(profile, "preferred_locations", []) or []) if l.strip()]
    unique_locs = list(dict.fromkeys(pref_locs))

    query = Q()
    for s in unique_skills:
        query |= Q(required_skills__icontains=s)
    for loc in unique_locs:
        query |= Q(location__icontains=loc)

    jobs_qs = Job.objects.filter(query).distinct().order_by("-created_at") if (unique_skills or unique_locs) else Job.objects.none()

    results = []
    for job in jobs_qs:
        req = (job.required_skills or "").lower()
        matched_skills = [s for s in unique_skills if s in req]
        skill_match_count = len(matched_skills)
        location_match = any(loc in (job.location or "").lower() for loc in unique_locs) if unique_locs else False

        skills_score = (skill_match_count / len(unique_skills) * 80) if unique_skills else 0
        location_score = 20 if location_match else 0
        match_percent = int(round(skills_score + location_score))

        results.append({
            "job": job,
            "match_percent": match_percent,
            "skill_match_count": skill_match_count,
            "skills_total": len(unique_skills),
            "location_match": location_match,
            "matched_skills": [s.title() for s in matched_skills[:5]],
        })

    results.sort(key=lambda x: (x["match_percent"], x["job"].created_at), reverse=True)

    return render(request, "jobs/recommended_jobs.html", {
        "results": results,
        "skills_list": [s.title() for s in unique_skills],
        "preferred_locations": [l.title() for l in unique_locs],
    })
