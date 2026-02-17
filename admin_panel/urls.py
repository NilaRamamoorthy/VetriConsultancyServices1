from django.urls import path
from . import views

app_name = "admin_panel"

urlpatterns = [
    path("", views.home, name="home"),

    # path("jobs/", views.jobs, name="jobs"),
    path('jobs/', views.admin_job_list, name='admin_job_list'),
    path('jobs/create/', views.admin_job_create, name='admin_job_create'),
    path('jobs/<int:pk>/edit/',views.admin_job_edit, name='admin_job_edit'),
    path('jobs/<int:pk>/delete/', views.admin_job_delete, name='admin_job_delete'),

    #Applicants
    path("applicants/", views.applicants, name="applicants"),
    path("applicants/<int:app_id>/schedule/", views.schedule_meeting, name="schedule_meeting"),


    # Meetings
    path("meetings/", views.meetings, name="meetings"),
    path("meetings/dashboard/", views.meetings_dashboard, name="meetings_dashboard"),
    path("meetings/<int:meeting_id>/status/", views.update_meeting_status, name="update_meeting_status"),
    path("meetings/<int:meeting_id>/finalize/", views.finalize_application, name="finalize_application"),
    path("meetings/<int:meeting_id>/",views.meeting_detail,name="meeting_detail"),

    # Courses
    # path("courses/", views.courses, name="courses"),
    path('courses/', views.course_list, name='courses'),
    path('courses/add/', views.course_create, name='course_add'),
    path('courses/<int:pk>/edit/', views.course_edit, name='course_edit'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),



     # Enrollments
    path('enrollments/', views.enrollment_list, name='enrollments'),
    path('enrollments/<int:pk>/edit/', views.enrollment_edit, name='enrollment_edit'),

    # Certificates (upload)
    path('enrollments/<int:pk>/certificate/', views.certificate_upload, name='certificate_upload'),
]
