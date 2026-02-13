from datetime import date, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .models import Plan, UserSubscription


# ----------------------
# Candidate: View available plans
# ----------------------
@login_required
def plans(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plans_qs = Plan.objects.all().order_by("price_monthly")

    sub = UserSubscription.objects.filter(user=request.user, is_active=True).select_related("plan").first()
    current_plan = sub.plan.name if (sub and sub.plan) else "free"

    return render(request, "subscriptions/plans.html", {
        "plans": plans_qs,
        "current_plan": current_plan,
    })


# ----------------------
# Candidate: Manage subscription (current plan + actions)
# ----------------------
@login_required
def manage_subscription(request):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()
    current_plan = sub.plan if (sub and sub.plan) else None

    return render(request, "subscriptions/manage.html", {
        "sub": sub,
        "current_plan": current_plan,
    })


# ----------------------
# Candidate: Simple checkout page (dummy payment)
# ----------------------
@login_required
def checkout(request, plan_name):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plan = get_object_or_404(Plan, name=plan_name)

    # prevent selecting same plan
    sub = UserSubscription.objects.filter(user=request.user, is_active=True).select_related("plan").first()
    if sub and sub.plan and sub.plan.name == plan.name:
        messages.info(request, "You are already on this plan.")
        return redirect("subscriptions:manage")

    return render(request, "subscriptions/checkout.html", {
        "plan": plan
    })


# ----------------------
# Candidate: Activate selected plan (Phase 1)
# NOTE: In real world, this is after successful payment webhook
# ----------------------
from datetime import date, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404

from .models import Plan, UserSubscription


# ----------------------
# Candidate: Activate selected plan (Phase 1)
# ----------------------
@login_required
def activate_plan(request, plan_name):
    if request.user.role != "candidate":
        return redirect("dashboard_redirect")

    plan = get_object_or_404(Plan, name=plan_name)
    cycle = request.GET.get("cycle", "none")  # monthly/yearly/none

    sub, _ = UserSubscription.objects.get_or_create(user=request.user)

    # ----------------------
    # Activate plan immediately (after dummy payment)
    # ----------------------
    sub.plan = plan
    sub.is_active = True
    sub.start_date = date.today()

    # ----------------------
    # Set end_date based on plan + cycle
    # ----------------------
    if plan.name == "free":
        sub.billing_cycle = "none"
        sub.end_date = None

    elif plan.name == "pro":
        # Pro supports monthly or yearly
        if cycle not in ["monthly", "yearly"]:
            cycle = "monthly"  # default if user didn't pick
        sub.billing_cycle = cycle
        sub.end_date = date.today() + timedelta(days=30 if cycle == "monthly" else 365)

    elif plan.name == "pro_plus":
        # Pro Plus yearly only
        sub.billing_cycle = "yearly"
        sub.end_date = date.today() + timedelta(days=365)

    sub.save()

    messages.success(request, f"✅ {plan.get_name_display()} plan activated ({sub.billing_cycle.title()})!")
    return redirect("subscriptions:manage")
