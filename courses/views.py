from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from subscriptions.utils import get_user_plan
from .models import Course, Enrollment
from .utils import can_view_courses, pro_plus_free_quota_available


# ----------------------
# Course Catalog (Pro / Pro Plus only)
# ----------------------
@login_required
def course_list(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    if not can_view_courses(request.user):
        messages.error(request, "Upgrade to Pro or Pro Plus to view VTS courses.")
        return redirect("subscriptions:plans")

    plan = get_user_plan(request.user)
    courses = Course.objects.filter(is_active=True)

    return render(request, "courses/course_list.html", {
        "courses": courses,
        "plan_name": plan.name if plan else "free",
        "free_quota_available": pro_plus_free_quota_available(request.user) 
                               if plan and plan.name == "pro_plus" else False,
    })


# ----------------------
# Start enrollment (decides free quota vs paid)
# ----------------------
@login_required
def start_enroll(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    if not can_view_courses(request.user):
        messages.error(request, "Upgrade to Pro or Pro Plus to enroll in VTS courses.")
        return redirect("subscriptions:plans")

    course = get_object_or_404(Course, id=course_id, is_active=True)
    plan = get_user_plan(request.user)

    # Already enrolled?
    if Enrollment.objects.filter(candidate=request.user, course=course).exists():
        messages.info(request, "You are already enrolled in this course.")
        return redirect("courses:my_courses")

    # Pro users: must pay
    if plan.name == "pro":
        return redirect("courses:course_checkout", course_id=course.id)

    # Pro Plus: choose free quota or paid
    if plan.name == "pro_plus":
        if pro_plus_free_quota_available(request.user):
            return redirect("courses:enroll_free_quota", course_id=course.id)
        else:
            return redirect("courses:course_checkout", course_id=course.id)

    # Free users: not allowed
    messages.error(request, "You are not allowed to enroll. Upgrade to Pro or Pro Plus.")
    return redirect("subscriptions:plans")


# ----------------------
# Enroll using Pro Plus free quota (lifetime)
# ----------------------
@login_required
def enroll_free_quota(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plan = get_user_plan(request.user)
    if not plan or plan.name != "pro_plus":
        return redirect("courses:course_list")

    course = get_object_or_404(Course, id=course_id, is_active=True)

    # Enforce free quota
    if not pro_plus_free_quota_available(request.user):
        messages.error(request, "Your Pro Plus free course quota has already been used.")
        return redirect("courses:course_list")

    # Prevent duplicate enrollment
    if Enrollment.objects.filter(candidate=request.user, course=course).exists():
        messages.info(request, "You are already enrolled in this course.")
        return redirect("courses:my_courses")

    Enrollment.objects.create(
        candidate=request.user,
        course=course,
        enrollment_type="free_quota",
        payment_status="paid",
        paid_amount=0
    )

    messages.success(request, "Enrolled using your Pro Plus free course quota!")
    return redirect("courses:my_courses")


# ----------------------
# Course checkout for paid enrollment (Pro / Pro Plus)
# ----------------------
@login_required
def course_checkout(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    if not can_view_courses(request.user):
        return redirect("dashboard_redirect")

    course = get_object_or_404(Course, id=course_id, is_active=True)
    plan = get_user_plan(request.user)

    # Already enrolled → redirect
    if Enrollment.objects.filter(candidate=request.user, course=course).exists():
        messages.info(request, "You are already enrolled in this course.")
        return redirect("courses:my_courses")

    return render(request, "courses/course_checkout.html", {
        "course": course,
        "plan_name": plan.name if plan else "free",
    })


# ----------------------
# Activate paid enrollment (dummy payment success)
# ----------------------
@login_required
def activate_paid_enrollment(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    if not can_view_courses(request.user):
        return redirect("dashboard_redirect")

    course = get_object_or_404(Course, id=course_id, is_active=True)
    plan = get_user_plan(request.user)

    # Already enrolled → block duplicate
    if Enrollment.objects.filter(candidate=request.user, course=course).exists():
        messages.info(request, "You are already enrolled in this course.")
        return redirect("courses:my_courses")

    Enrollment.objects.create(
        candidate=request.user,
        course=course,
        enrollment_type="paid",
        payment_status="paid",
        paid_amount=course.price
    )

    messages.success(request, "Payment successful! You are enrolled.")
    return redirect("courses:my_courses")


# ----------------------
# Candidate: My Courses (free + paid)
# ----------------------
@login_required
def my_courses(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    enrollments = Enrollment.objects.filter(candidate=request.user).select_related("course")

    return render(request, "courses/my_courses.html", {
        "enrollments": enrollments
    })
