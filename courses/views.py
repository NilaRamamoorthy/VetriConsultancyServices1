from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from subscriptions.utils import get_user_plan
from .models import Course, Enrollment
from .utils import can_view_courses, pro_plus_free_quota_available


# ----------------------
# Course Catalog (Pro/Pro Plus only)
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
        "free_quota_available": pro_plus_free_quota_available(request.user) if (plan and plan.name == "pro_plus") else False,
    })


# ----------------------
# Enroll (decides: free quota vs checkout)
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

    # Pro users must pay
    if plan.name == "pro":
        return redirect("courses:course_checkout", course_id=course.id)

    # Pro Plus: show choice (use free quota if available, else pay)
    if plan.name == "pro_plus":
        return redirect("courses:enroll_options", course_id=course.id)

    # Safety fallback (shouldn't happen because we blocked Free)
    messages.error(request, "You are not allowed to enroll.")
    return redirect("dashboard_redirect")


# ----------------------
# Pro Plus enroll options page (free quota or paid)
# ----------------------
@login_required
def enroll_options(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plan = get_user_plan(request.user)
    if not plan or plan.name != "pro_plus":
        return redirect("courses:course_list")

    course = get_object_or_404(Course, id=course_id, is_active=True)

    quota_ok = pro_plus_free_quota_available(request.user)

    return render(request, "courses/enroll_options.html", {
        "course": course,
        "free_quota_available": quota_ok,
    })


# ----------------------
# Use free quota (Pro Plus lifetime)
# ----------------------
@login_required
def enroll_free_quota(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plan = get_user_plan(request.user)
    if not plan or plan.name != "pro_plus":
        return redirect("courses:course_list")

    course = get_object_or_404(Course, id=course_id, is_active=True)

    if not pro_plus_free_quota_available(request.user):
        messages.error(request, "Your Pro Plus free course quota has already been used.")
        return redirect("courses:course_list")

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
# Dummy checkout (paid enrollment)
# ----------------------
@login_required
def course_checkout(request, course_id):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    if not can_view_courses(request.user):
        return redirect("dashboard_redirect")

    course = get_object_or_404(Course, id=course_id, is_active=True)
    plan = get_user_plan(request.user)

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
# Candidate: My Courses (paid + free)
# ----------------------
@login_required
def my_courses(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    enrollments = Enrollment.objects.filter(candidate=request.user).select_related("course")

    return render(request, "courses/my_courses.html", {
        "enrollments": enrollments
    })
