from django.shortcuts import render, redirect
from .models import CandidateProfile, ConsultantProfile
from jobs.models import Job
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.contrib.auth import login, logout

from .forms import SignupForm, LoginForm

# ----------------------
# Signup view
# ----------------------
def signup_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard_redirect")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password1"])
            user.save()

            # NOTE: Your signals will create CandidateProfile/ConsultantProfile
            # NOTE: Your subscription signal will assign Free plan to candidates (if configured)
            login(request, user)
            return redirect("dashboard_redirect")
    else:
        form = SignupForm()

    return render(request, "users/signup.html", {"form": form})


# ----------------------
# Login view (redirect to dashboard_redirect after login)
# ----------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard_redirect")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data["user"]
            login(request, user)

            # ✅ important line
            return redirect("dashboard_redirect")
    else:
        form = LoginForm()

    return render(request, "users/login.html", {"form": form})



# ----------------------
# Logout view
# ----------------------
@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


# ----------------------
# Redirect user to correct dashboard based on role
# ----------------------
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

@login_required
def dashboard_redirect(request):

    # ----------------------
    # Admin dashboard
    # ----------------------
    if request.user.is_staff:
        return redirect("admin_panel:home")

    # ----------------------
    # Candidate dashboard
    # ----------------------
    if request.user.role == "candidate":
        return redirect("candidate_dashboard")

    # ----------------------
    # Consultant dashboard
    # ----------------------
    if request.user.role == "consultant":
        return redirect("consultant_dashboard")

    return redirect("login")


# ----------------------
# Candidate Dashboard View
# ----------------------
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from .models import CandidateProfile

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from subscriptions.models import UserSubscription
from applications.models import JobApplication
from meetings.models import MockInterview
from consultant_sessions.models import ConsultantSession
from assistant_bot.models import ChatMessage

from assistant_bot.utils import chatbot_quota
# users/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from subscriptions.models import UserSubscription
from applications.models import JobApplication
from meetings.models import MockInterview
from consultant_sessions.models import ConsultantSession
from resume_optimizer.models import ResumeOptimization
from assistant_bot.utils import chatbot_quota


@login_required
def candidate_dashboard(request):
    user = request.user

    # Month start
    month_start = timezone.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    # Subscription & plan
    subscription = (
        UserSubscription.objects
        .filter(user=user)
        .select_related("plan")
        .first()
    )
    plan = subscription.plan if subscription and subscription.plan else None

    # Limits (0 = unlimited, None = not included)
    app_limit = plan.max_applications if plan else None
    mock_limit = plan.max_mock_interviews if plan else None
    consultant_limit = plan.consultant_sessions_per_month if plan else None
    resume_limit = plan.max_resume_optimizations if plan else None

    # Used counts (MONTHLY)
    apps_used = JobApplication.objects.filter(candidate=user, applied_at__gte=month_start).count()
    mock_used = MockInterview.objects.filter(candidate=user, created_at__gte=month_start).count()
    consultant_used = ConsultantSession.objects.filter(candidate=user, created_at__gte=month_start).count()
    resume_used = ResumeOptimization.objects.filter(user=user, created_at__gte=month_start).count()

    # Chatbot quota
    chatbot_info = chatbot_quota(user)
    chatbot_limit = chatbot_info["limit"]
    chatbot_used = chatbot_info["used"]

    # Helper: quota display
    def quota(limit, used, unlimited_zero=False):
        """
        Returns dict: {limit, used, remaining, percent, remaining_display}
        """
        if limit is None:
            # Feature not included in plan
            return {
                "limit": "Not Included",
                "used": used,
                "remaining": 0,
                "percent": 0,
                "remaining_display": 0
            }

        if unlimited_zero and limit == 0:
            # Unlimited feature
            return {
                "limit": "Unlimited",
                "used": used,
                "remaining": None,  # numeric not needed
                "percent": 0,
                "remaining_display": "Unlimited"
            }

        remaining = max(limit - used, 0)
        percent = int((used / limit) * 100) if limit > 0 else 0
        return {
            "limit": limit,
            "used": used,
            "remaining": remaining,
            "percent": percent,
            "remaining_display": remaining
        }

    context = {
        "applications_quota": quota(app_limit, apps_used, unlimited_zero=True),
        "chatbot_quota": quota(chatbot_limit, chatbot_used, unlimited_zero=True),
        "mock_quota": quota(mock_limit, mock_used),
        "consultant_quota": quota(consultant_limit, consultant_used),
        "resume_quota": quota(resume_limit, resume_used),
    }

    return render(request, "users/candidate_dashboard.html", context)

# ----------------------
# Consultant Dashboard View
# ----------------------
def consultant_dashboard(request):
    user = request.user
    profile = ConsultantProfile.objects.get(user=user)

    # Placeholder: jobs posted by this consultant
    posted_jobs = Job.objects.filter(posted_by=user)

    context = {
        'profile': profile,
        'posted_jobs': posted_jobs,
    }
    return render(request, 'users/consultant_dashboard.html', context)


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import CandidateProfile, ConsultantProfile
from .forms import CandidateProfileForm, ConsultantProfileForm, UserBasicForm

# ----------------------
# My Profile (Candidate/Consultant)
# ----------------------
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
@login_required
def my_profile(request):
    user_form = UserBasicForm(instance=request.user)

    if request.user.role == "candidate":
        profile = get_object_or_404(CandidateProfile, user=request.user)
        profile_form = CandidateProfileForm(instance=profile)

        if request.method == "POST":
            user_form = UserBasicForm(request.POST, request.FILES, instance=request.user)
            profile_form = CandidateProfileForm(request.POST, request.FILES, instance=profile)

            # Skills JSON
            skills_data = request.POST.get("skills_json", "[]")
            try:
                skills_list = json.loads(skills_data)
                if not isinstance(skills_list, list):
                    skills_list = []
            except json.JSONDecodeError:
                skills_list = []

            # Preferred locations JSON
            pref_data = request.POST.get("preferred_locations_json", "[]")
            try:
                pref_list = json.loads(pref_data)
                if not isinstance(pref_list, list):
                    pref_list = []
            except json.JSONDecodeError:
                pref_list = []

            if user_form.is_valid() and profile_form.is_valid():
                # Save user form (profile_image, etc.)
                user_form.save()

                profile_obj = profile_form.save(commit=False)
                profile_obj.skills = skills_list
                profile_obj.preferred_locations = pref_list

                # ✅ Handle resume upload
                if 'resume' in request.FILES:
                    profile_obj.resume = request.FILES['resume']

                profile_obj.save()

                return redirect("my_profile")

        return render(request, "users/my_profile.html", {
            "user_form": user_form,
            "profile_form": profile_form,
            "skills": profile.skills,
            "preferred_locations": getattr(profile, "preferred_locations", []),
            "completeness": profile.profile_completeness(),
            "editing": request.GET.get("edit") == "1",
            "profile": profile,
        })

    # ---------------------- Consultant section ----------------------
    profile = get_object_or_404(ConsultantProfile, user=request.user)
    profile_form = ConsultantProfileForm(instance=profile)

    if request.method == "POST":
        user_form = UserBasicForm(request.POST, request.FILES, instance=request.user)
        profile_form = ConsultantProfileForm(request.POST, request.FILES, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            return redirect("my_profile")

    return render(request, "users/my_profile.html", {
        "user_form": user_form,
        "profile_form": profile_form,
        "role": "consultant",
    })
