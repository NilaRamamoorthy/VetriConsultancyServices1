from django.urls import path
from . import views

app_name = "applications"

urlpatterns = [
    # ----------------------
    # Candidate
    # ----------------------
    path("apply/<int:job_id>/", views.apply_to_job, name="apply_to_job"),
    path("mine/", views.my_applications, name="my_applications"),

    # ----------------------
    # Consultant
    # ----------------------
    path("consultant/", views.consultant_applicants, name="consultant_applicants"),
    path("consultant/<int:app_id>/status/", views.update_application_status, name="update_application_status"),
]
