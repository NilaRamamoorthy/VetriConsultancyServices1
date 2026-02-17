from django.urls import path
from . import views

app_name = "courses"

urlpatterns = [
    path("", views.course_list, name="course_list"),
    path("mine/", views.my_courses, name="my_courses"),

    path("enroll/<int:course_id>/", views.start_enroll, name="start_enroll"),

    # Pro Plus options
    # path("enroll/<int:course_id>/options/", views.enroll_options, name="enroll_options"),
    path("enroll/<int:course_id>/free/", views.enroll_free_quota, name="enroll_free_quota"),

    # Paid checkout
    path("checkout/<int:course_id>/", views.course_checkout, name="course_checkout"),
    path("checkout/<int:course_id>/activate/", views.activate_paid_enrollment, name="activate_paid_enrollment"),
]
