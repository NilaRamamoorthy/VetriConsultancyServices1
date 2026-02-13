from django.urls import path
from .views import plans, manage_subscription, checkout, activate_plan

app_name = "subscriptions"

urlpatterns = [
    path("plans/", plans, name="plans"),
    path("manage/", manage_subscription, name="manage"),
    path("checkout/<str:plan_name>/", checkout, name="checkout"),
    path("activate/<str:plan_name>/", activate_plan, name="activate_plan"),

]
