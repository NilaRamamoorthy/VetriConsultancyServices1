from django.urls import path
from . import views

app_name = "assistant_bot"

urlpatterns = [
    path("messages/", views.chat_widget, name="messages"),
    path("send/", views.send_message, name="send"),
]
