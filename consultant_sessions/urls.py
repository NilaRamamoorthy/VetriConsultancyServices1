from django.urls import path
from . import views

app_name = "consultant_sessions"

urlpatterns = [
    # candidate
    path("mine/", views.my_consultant_sessions, name="my_sessions"),
    path("request/", views.request_consultant_session, name="request_session"),

    # consultant
    path("consultant/", views.consultant_sessions, name="consultant_sessions"),
    path('consultant-sessions/consultant/', views.consultant_sessions, name='consultant_sessions'),
    path('consultant-sessions/<int:pk>/complete/', views.consultant_complete_session, name='consultant_complete_session'),


    # admin
    path("admin/", views.admin_sessions_list, name="admin_list"),
    path("admin/<int:pk>/", views.admin_update_session, name="admin_update_session"),
]
