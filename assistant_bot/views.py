from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import ChatMessage
from .services import generate_bot_response, can_use_chatbot


@login_required
def chat_widget(request):
    from .utils import chatbot_quota

    if request.user.role != "candidate":
        return JsonResponse({"error": "Only candidates allowed"}, status=403)

    from .services import can_use_chatbot

    messages = ChatMessage.objects.filter(user=request.user)
    data = [{"message": m.message, "is_bot": m.is_bot} for m in messages]

    quota_info = chatbot_quota(request.user)
    
    return JsonResponse({
        "messages": data,
        "quota": quota_info
    })



@login_required
def send_message(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    text = request.POST.get("message")
    if not text:
        return JsonResponse({"error": "Empty message"}, status=400)

    ChatMessage.objects.create(user=request.user, message=text, is_bot=False)
    reply = generate_bot_response(request.user, text)
    ChatMessage.objects.create(user=request.user, message=reply, is_bot=True)
    return JsonResponse({"reply": reply})
