from django.urls import path
from .views import (
    candidate_dashboard,
    consultant_dashboard,
    dashboard_redirect,
    signup_view,
    login_view,
    logout_view,
    my_profile
)

urlpatterns = [
    # ----------------------
    # Auth pages
    # ----------------------
    path("login/", login_view, name="login"),
    path("signup/", signup_view, name="signup"),
    path("logout/", logout_view, name="logout"),

    # ----------------------
    # Dashboards
    # ----------------------
    path("candidate/", candidate_dashboard, name="candidate_dashboard"),
    path("consultant/", consultant_dashboard, name="consultant_dashboard"),

    path("profile/", my_profile, name="my_profile"),


    # ----------------------
    # Root path
    # ----------------------
    path("", dashboard_redirect, name="dashboard_redirect"),
]
