from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import ChatMessage
from .services import generate_bot_response
from subscriptions.models import UserSubscription
from datetime import date

# ----------------------
# Utility: Reset monthly quota if needed
# ----------------------
def enforce_chatbot_quota(subscription: UserSubscription):
    today = date.today()
    if not subscription.last_reset_date or subscription.last_reset_date.month != today.month:
        subscription.chatbot_queries_used = 0
        subscription.last_reset_date = today
        subscription.save()

# ----------------------
# Get current quota info for frontend
# ----------------------
def chatbot_quota(user):
    sub = UserSubscription.objects.filter(user=user).select_related("plan").first()
    if not sub or not sub.plan or sub.plan.max_chatbot_queries is None:
        return {"limit": 0, "used": 0, "remaining": 0}

    sub.reset_monthly_usage()

    limit = sub.plan.max_chatbot_queries  # None not included, 0 unlimited
    used = sub.chatbot_queries_used

    remaining = None if limit == 0 else max(limit - used, 0)

    return {"limit": limit, "used": used, "remaining": remaining}

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from .models import ChatMessage
from .services import generate_bot_response
from subscriptions.models import UserSubscription
from .utils import chatbot_quota


@login_required
def chat_widget(request):
    if request.user.role != "candidate":
        return JsonResponse({"error": "Only candidates allowed"}, status=403)

    quota = chatbot_quota(request.user)

    # If no access: return upgrade payload with empty messages
    if quota.get("no_access"):
        return JsonResponse({
            "messages": [],
            "quota": quota,
            "no_access": True,
            "upgrade_message": "Chatbot is available for Pro & Pro Plus users. Please upgrade your plan to chat.",
            "upgrade_url": "/subscriptions/plans/",
        }, status=200)

    messages_qs = ChatMessage.objects.filter(user=request.user).order_by("created_at")
    data = [{"message": m.message, "is_bot": m.is_bot} for m in messages_qs]

    return JsonResponse({
        "messages": data,
        "quota": quota
    }, status=200)


@login_required
def send_message(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    if request.user.role != "candidate":
        return JsonResponse({"error": "Only candidates allowed"}, status=403)

    text = (request.POST.get("message") or "").strip()
    if not text:
        return JsonResponse({"error": "Empty message"}, status=400)

    quota = chatbot_quota(request.user)

    # No access => return upgrade message (NO 403)
    if quota.get("no_access"):
        return JsonResponse({
            "no_access": True,
            "upgrade_message": "Chatbot is available for Pro & Pro Plus users. Please upgrade your plan to chat.",
            "upgrade_url": "/subscriptions/plans/",
            "quota": quota
        }, status=200)

    # Quota exceeded for limited plan
    if quota["limit"] not in (0, None) and quota["remaining"] <= 0:
        return JsonResponse({
            "quota_exceeded": True,
            "upgrade_message": "You’ve reached your chatbot quota. Upgrade to Pro Plus for unlimited chatbot access.",
            "upgrade_url": "/subscriptions/plans/",
            "quota": quota
        }, status=200)

    # Subscription object needed to increment usage
    sub = UserSubscription.objects.filter(user=request.user).select_related("plan").first()

    try:
        # Save user message
        ChatMessage.objects.create(user=request.user, message=text, is_bot=False)

        # Generate response
        reply = generate_bot_response(request.user, text)

        # Save bot reply
        ChatMessage.objects.create(user=request.user, message=reply, is_bot=True)

        # Increment usage always (even unlimited) so used count makes sense
        sub.reset_monthly_usage()
        sub.chatbot_queries_used = (sub.chatbot_queries_used or 0) + 1
        sub.save(update_fields=["chatbot_queries_used", "last_reset_date"])

        # Return updated quota
        new_quota = chatbot_quota(request.user)

        return JsonResponse({
            "reply": reply,
            "quota": new_quota
        }, status=200)

    except Exception as e:
        print("CHATBOT ERROR:", str(e))
        return JsonResponse({"error": "Chatbot failed"}, status=500)
