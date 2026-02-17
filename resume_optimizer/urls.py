from django.urls import path
from . import views

app_name = "resume_optimizer"

urlpatterns = [
    path("optimize/", views.optimize_resume, name="optimize_resume"),
]
