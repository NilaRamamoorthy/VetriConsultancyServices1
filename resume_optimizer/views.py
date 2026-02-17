# resume_optimizer/views.py
from django.contrib import messages
from django.shortcuts import redirect, render
from users.models import CandidateProfile
from subscriptions.models import UserSubscription
from .models import ResumeOptimization
from .utils import extract_resume_text, basic_resume_score
from django.contrib.auth.decorators import login_required
@login_required
def optimize_resume(request):
    try:
        profile = CandidateProfile.objects.get(user=request.user)
    except CandidateProfile.DoesNotExist:
        messages.error(request, "Candidate profile not found.")
        return redirect("my_profile")

    try:
        subscription = request.user.usersubscription
    except UserSubscription.DoesNotExist:
        messages.error(request, "You need an active subscription to optimize your resume.")
        return redirect("my_profile")

    subscription.reset_monthly_usage()

    # Quota check
    if subscription.resume_optimizations_used >= subscription.plan.max_resume_optimizations:
        messages.error(request, "Resume optimization quota exceeded.")
        return redirect("my_profile")

    if not profile.resume:
        messages.error(request, "Please upload a resume first.")
        return redirect("my_profile")

    # Extract text safely
    try:
        text = extract_resume_text(profile.resume)
    except Exception as e:
        messages.error(request, f"Failed to read resume: {str(e)}")
        return redirect("my_profile")

    # Get suggestions and score
    score, suggestions = basic_resume_score(text)

    # Save optimization history
    ResumeOptimization.objects.create(
        user=request.user,
        original_resume=profile.resume,
        optimized_text="\n".join(suggestions),
        score=score
    )

    # Increment quota
    subscription.resume_optimizations_used += 1
    subscription.save(update_fields=["resume_optimizations_used"])

    return render(request, "resume_optimizer/result.html", {
        "score": score,
        "suggestions": suggestions,
        "resume_name": profile.resume.name.split('/')[-1],
    })
