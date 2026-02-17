from jobs.models import Job
from subscriptions.models import UserSubscription

def can_use_chatbot(user):
    sub = UserSubscription.objects.filter(user=user).select_related("plan").first()
    if not sub or not sub.plan:
        return False
    return sub.plan.name in ["pro", "pro_plus"]


def get_best_job(user):
    profile = getattr(user, "candidateprofile", None)
    if not profile or not profile.skills:
        return None

    skills = profile.skills
    best_job = None
    best_score = 0
    jobs = Job.objects.all()

    for job in jobs:
        score = 0
        req = (job.required_skills or "").lower()
        for skill in skills:
            if skill.lower() in req:
                score += 1
        if score > best_score:
            best_score = score
            best_job = job
    return best_job


def generate_bot_response(user, message):
    msg = message.lower()

    if "recommend" in msg or "job" in msg:
        job = get_best_job(user)
        if job:
            # Generate clickable link to job detail
            job_url = f"/jobs/{job.id}/"  # matches your URL pattern
            return (
                f'I found a job matching your skills:<br>'
                f'<strong>{job.title} at {job.company_name}</strong><br>'
                f'<a href="{job_url}" target="_blank">View Job</a>'
            )
        return "Please add skills in your profile so I can recommend jobs."

    if "course" in msg or "training" in msg:
        return "Pro users can enroll in VTS courses. Pro Plus users get 1 free course."

    if "limit" in msg or "apply" in msg:
        return "Free: 20/month<br>Pro: 100/month<br>Pro Plus: Unlimited"

    if "hello" in msg or "hi" in msg:
        return "Hello! I am your VTS assistant. I can recommend jobs and guide you."

    return "I can help with jobs, courses, and applications."
