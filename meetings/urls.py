from django.urls import path
from . import views

app_name = "meetings"

urlpatterns = [
    # Admin
    path("admin/shortlisted/", views.shortlisted_queue, name="shortlisted_queue"),
    path("admin/schedule/<int:app_id>/", views.schedule_meeting, name="schedule_meeting"),

    # Candidate
    path("mine/", views.my_meetings, name="my_meetings"),

    # Consultant
    path("consultant/", views.consultant_meetings, name="consultant_meetings"),
    # Consultant: submit report
    path("consultant/report/<int:meeting_id>/", views.submit_meeting_report, name="submit_meeting_report"),


     # Candidate
    path("mock/", views.my_mock_interviews, name="my_mock_interviews"),
    path("mock/request/", views.request_mock_interview, name="request_mock_interview"),

    # Admin
    path("admin/mock/", views.admin_mock_interviews, name="admin_mock_interviews"),
    path("admin/mock/<int:pk>/", views.admin_update_mock_interview, name="admin_update_mock_interview"),
    



]
