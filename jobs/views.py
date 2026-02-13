from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from .models import Job, SavedJob
from users.decorators import consultant_required
from .forms import JobForm
from users.models import CandidateProfile

# ----------------------
# Job list (with simple search)
# ----------------------
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Job, SavedJob

# ----------------------
# Job list with search + filters
# ----------------------
@login_required
def job_list(request):
    q = (request.GET.get("q") or "").strip()
    location = (request.GET.get("location") or "").strip()
    job_type = (request.GET.get("job_type") or "").strip()
    industry = (request.GET.get("industry") or "").strip()
    experience = (request.GET.get("experience") or "").strip()

    jobs = Job.objects.all().order_by("-created_at")

    # ----------------------
    # Search (title/company/skills/industry/location)
    # ----------------------
    if q:
        jobs = jobs.filter(
            Q(title__icontains=q) |
            Q(company_name__icontains=q) |
            Q(required_skills__icontains=q) |
            Q(location__icontains=q) |
            Q(industry__icontains=q)
        )

    # ----------------------
    # Filters
    # ----------------------
    if location:
        jobs = jobs.filter(location__icontains=location)

    if job_type:
        jobs = jobs.filter(job_type__iexact=job_type)

    if industry:
        jobs = jobs.filter(industry__icontains=industry)

    if experience:
        jobs = jobs.filter(experience_level__icontains=experience)

    # ----------------------
    # Saved jobs (for Save button state)
    # ----------------------
    saved_job_ids = set(
        SavedJob.objects.filter(user=request.user).values_list("job_id", flat=True)
    )

    # ----------------------
    # Options for dropdowns (dynamic)
    # ----------------------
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
# Job detail
# ----------------------
@login_required
def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
    return render(request, "jobs/job_detail.html", {"job": job, "is_saved": is_saved})


# ----------------------
# Save/Unsave job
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

from django.contrib.auth.decorators import login_required
from .models import SavedJob

# ----------------------
# Candidate: Saved Jobs
# ----------------------
@login_required
def saved_jobs(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    saved = (
        SavedJob.objects
        .filter(user=request.user)
        .select_related("job")
        .order_by("-created_at")
    )

    return render(request, "jobs/saved_jobs.html", {
        "saved_jobs": saved
    })


# ----------------------
# Apply job (temporary placeholder)
# We'll connect to applications app later
# ----------------------
@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    # For now just redirect back with a message later
    # Next step: create JobApplication model and enforce quota.
    return redirect("jobs:job_detail", job_id=job.id)




# ----------------------
# Consultant: My Jobs list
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


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q

from users.models import CandidateProfile
from .models import Job

# ----------------------
# Recommended Jobs (Candidate)
# Adds: match %, skill match count, location match
# ----------------------

@login_required
def recommended_jobs(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    profile = get_object_or_404(CandidateProfile, user=request.user)

    # ----------------------
    # Candidate skills (list)
    # ----------------------
    skills_list = [s.strip().lower() for s in (profile.skills or []) if s and s.strip()]
    unique_skills = list(dict.fromkeys(skills_list))  # remove duplicates, keep order

    # ----------------------
    # Preferred locations (list)
    # ----------------------
    pref_locs = [l.strip().lower() for l in (getattr(profile, "preferred_locations", []) or []) if l and l.strip()]
    unique_locs = list(dict.fromkeys(pref_locs))

    # ----------------------
    # Base query: match any skill OR any preferred location
    # ----------------------
    query = Q()

    for s in unique_skills:
        query |= Q(required_skills__icontains=s)

    for loc in unique_locs:
        query |= Q(location__icontains=loc)

    jobs_qs = (
        Job.objects.filter(query).distinct().order_by("-created_at")
        if (unique_skills or unique_locs)
        else Job.objects.none()
    )

    # ----------------------
    # Build enriched results with match stats
    # ----------------------
    results = []
    for job in jobs_qs:
        req = (job.required_skills or "").lower()
        matched_skills = [s for s in unique_skills if s in req]
        skill_match_count = len(matched_skills)

        # Location match (any preferred location matches job.location)
        job_loc = (job.location or "").lower()
        location_match = any(loc in job_loc for loc in unique_locs) if unique_locs else False

        # ----------------------
        # Match percentage
        # 80% skills + 20% location
        # ----------------------
        if unique_skills:
            skills_score = (skill_match_count / len(unique_skills)) * 80
        else:
            skills_score = 0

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

    # Sort by match % desc, then latest
    results.sort(key=lambda x: (x["match_percent"], x["job"].created_at), reverse=True)

    return render(request, "jobs/recommended_jobs.html", {
        "results": results,
        "skills_list": [s.title() for s in unique_skills],
        "preferred_locations": [l.title() for l in unique_locs],
    })
