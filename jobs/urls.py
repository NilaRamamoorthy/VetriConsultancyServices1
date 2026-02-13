from django.urls import path
from . import views

app_name = "jobs"

urlpatterns = [
    # ----------------------
    # Candidate/public views (keep for later)
    # ----------------------
    path("", views.job_list, name="job_list"),
    path("<int:job_id>/", views.job_detail, name="job_detail"),
    path("<int:job_id>/save/", views.toggle_save_job, name="toggle_save_job"),
    path("<int:job_id>/apply/", views.apply_job, name="apply_job"),
    path("saved/", views.saved_jobs, name="saved_jobs"),
    path("recommended/", views.recommended_jobs, name="recommended_jobs"),


    # ----------------------
    # Consultant views
    # ----------------------
    path("consultant/", views.consultant_jobs, name="consultant_jobs"),
    path("consultant/create/", views.job_create, name="job_create"),
    path("consultant/<int:job_id>/edit/", views.job_edit, name="job_edit"),
    path("consultant/<int:job_id>/delete/", views.job_delete, name="job_delete"),
]
