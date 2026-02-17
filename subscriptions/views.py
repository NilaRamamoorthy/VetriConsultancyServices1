from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone

from .models import Plan, UserSubscription

# ----------------------
# List all plans
# ----------------------
@login_required
def plans(request):
    plans = Plan.objects.all()
    # Get current plan
    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()
    current_plan = sub.plan.name if sub and sub.plan else "free"

    return render(request, "subscriptions/plans.html", {
        "plans": plans,
        "current_plan": current_plan
    })


# ----------------------
# Manage subscription
# ----------------------
@login_required
def manage_subscription(request):
    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()
    return render(request, "subscriptions/manage.html", {"sub": sub})


# ----------------------
# Checkout page (dummy payment)
# ----------------------
@login_required
def checkout(request, plan_name):
    plan = get_object_or_404(Plan, name=plan_name)

    # Free plan: redirect to activation directly
    if plan.name == "free":
        return redirect("subscriptions:activate_plan", plan_name=plan.name)

    # Dummy checkout page: display plan and “Pay & Activate”
    return render(request, "subscriptions/checkout.html", {"plan": plan})


# ----------------------
# Activate plan (dummy payment success)
# ----------------------
@login_required
def activate_plan(request, plan_name):
    plan = get_object_or_404(Plan, name=plan_name)

    # Get or create subscription
    sub, _ = UserSubscription.objects.get_or_create(user=request.user)

    # Activate plan
    sub.plan = plan
    sub.start_date = timezone.now()
    
    # For yearly billing, set end_date 1 year later
    if plan.name == "pro":
        # Optional: handle monthly/yearly via query param
        cycle = request.GET.get("cycle", "yearly")
        if cycle == "monthly":
            sub.end_date = timezone.now().replace(month=timezone.now().month + 1)
        else:
            sub.end_date = timezone.now().replace(year=timezone.now().year + 1)
    else:
        # Free or Pro Plus yearly
        sub.end_date = timezone.now().replace(year=timezone.now().year + 1)

    sub.save()

    messages.success(request, f"{plan.get_name_display} plan activated successfully!")
    return redirect("subscriptions:manage")



# from datetime import date, timedelta
# from django.contrib import messages
# from django.contrib.auth.decorators import login_required
# from django.shortcuts import render, redirect, get_object_or_404

# from .models import Plan, UserSubscription


# # ----------------------
# # Candidate: View available plans
# # ----------------------
# @login_required
# def plans(request):
#     if request.user.role != "candidate":
#         return redirect("dashboard_redirect")

#     plans_qs = Plan.objects.all().order_by("price_monthly")

#     sub = UserSubscription.objects.filter(user=request.user, is_active=True).select_related("plan").first()
#     current_plan = sub.plan.name if (sub and sub.plan) else "free"

#     return render(request, "subscriptions/plans.html", {
#         "plans": plans_qs,
#         "current_plan": current_plan,
#     })


# # ----------------------
# # Candidate: Manage subscription (current plan + actions)
# # ----------------------
# @login_required
# def manage_subscription(request):
#     if request.user.role != "candidate":
#         return redirect("dashboard_redirect")

#     sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()
#     current_plan = sub.plan if (sub and sub.plan) else None

#     return render(request, "subscriptions/manage.html", {
#         "sub": sub,
#         "current_plan": current_plan,
#     })


# # ----------------------
# # Candidate: Simple checkout page (dummy payment)
# # ----------------------
# import razorpay
# from django.conf import settings
# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth.decorators import login_required
# from django.contrib import messages

# from .models import Plan, UserSubscription

# @login_required
# def checkout(request, plan_name):
#     plan = get_object_or_404(Plan, name=plan_name)

#     # Free plan: no payment
#     if plan.name == "free":
#         messages.info(request, "Free plan activated.")
#         return redirect("subscriptions:activate_plan", plan.name)

#     import razorpay
#     from django.conf import settings

#     client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

#     # Amount in paise
#     if plan.name == "pro":
#         amount = 8999 * 100
#     elif plan.name == "pro_plus":
#         amount = 29999 * 100
#     else:
#         messages.error(request, "Invalid plan.")
#         return redirect("subscriptions:plans")

#     # Create Razorpay order
#     razorpay_order = client.order.create(dict(amount=amount, currency="INR", payment_capture="1"))

#     request.session["razorpay_order_id"] = razorpay_order["id"]
#     request.session["plan_name"] = plan.name

#     return render(request, "subscriptions/razorpay_checkout.html", {
#         "plan": plan,
#         "order_id": razorpay_order["id"],
#         "amount": amount,
#         "razorpay_key": settings.RAZORPAY_KEY_ID,
#     })



# @login_required
# def activate_plan(request, plan_name):
#     plan = get_object_or_404(Plan, name=plan_name)

#     # Free plan: activate directly
#     if plan.name == "free":
#         UserSubscription.objects.update_or_create(user=request.user, defaults={"plan": plan})
#         messages.success(request, "Free plan activated.")
#         return redirect("subscriptions:manage")

#     # Paid plan: check Razorpay payment
#     payment_id = request.GET.get("payment_id")  # This comes from Razorpay success callback
#     razorpay_order_id = request.session.get("razorpay_order_id")
#     plan_session_name = request.session.get("plan_name")

#     if not payment_id or not razorpay_order_id or plan_session_name != plan.name:
#         messages.error(request, "Payment not completed or invalid session.")
#         return redirect("subscriptions:plans")

#     # Save subscription
#     UserSubscription.objects.update_or_create(user=request.user, defaults={"plan": plan})
#     messages.success(request, f"{plan.get_name_display} plan activated successfully.")
#     return redirect("subscriptions:manage")

# import razorpay
# from datetime import timedelta, date
# from django.conf import settings
# from django.http import JsonResponse
# from django.shortcuts import redirect
# from django.views.decorators.csrf import csrf_exempt

# from .models import Plan, Payment, UserSubscription


# # -----------------------------
# # CREATE RAZORPAY ORDER
# # -----------------------------
# def create_order(request, plan_name):
#     user = request.user
#     cycle = request.GET.get("cycle", "monthly")

#     plan = Plan.objects.get(name=plan_name)

#     if cycle == "monthly":
#         amount = plan.price_monthly * 100
#     else:
#         amount = plan.price_yearly * 100

#     client = razorpay.Client(
#         auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
#     )

#     order = client.order.create({
#         "amount": amount,
#         "currency": "INR",
#         "payment_capture": 1
#     })

#     Payment.objects.create(
#         user=user,
#         plan=plan,
#         billing_cycle=cycle,
#         amount=amount,
#         razorpay_order_id=order["id"]
#     )

#     return JsonResponse({
#         "order_id": order["id"],
#         "key": settings.RAZORPAY_KEY_ID,
#         "amount": amount
#     })


# # -----------------------------
# # VERIFY PAYMENT
# # -----------------------------
# @csrf_exempt
# def verify_payment(request):
#     if request.method == "POST":

#         order_id = request.POST.get("razorpay_order_id")
#         payment_id = request.POST.get("razorpay_payment_id")
#         signature = request.POST.get("razorpay_signature")

#         client = razorpay.Client(
#             auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
#         )

#         try:
#             client.utility.verify_payment_signature({
#                 "razorpay_order_id": order_id,
#                 "razorpay_payment_id": payment_id,
#                 "razorpay_signature": signature
#             })

#             payment = Payment.objects.get(razorpay_order_id=order_id)
#             payment.razorpay_payment_id = payment_id
#             payment.razorpay_signature = signature
#             payment.is_paid = True
#             payment.save()

#             # 🔥 ACTIVATE SUBSCRIPTION
#             if payment.billing_cycle == "monthly":
#                 end_date = date.today() + timedelta(days=30)
#             else:
#                 end_date = date.today() + timedelta(days=365)

#             UserSubscription.objects.update_or_create(
#                 user=payment.user,
#                 defaults={
#                     "plan": payment.plan,
#                     "billing_cycle": payment.billing_cycle,
#                     "start_date": date.today(),
#                     "end_date": end_date,
#                     "is_active": True
#                 }
#             )

#             return redirect("subscriptions:plans")

#         except Exception as e:
#             print("Verification failed:", e)
#             return redirect("subscriptions:plans")

