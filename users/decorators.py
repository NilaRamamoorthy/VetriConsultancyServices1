from django.shortcuts import redirect
from django.contrib import messages

# ----------------------
# Restrict views to consultants only
# ----------------------
def consultant_required(view_func):
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        if request.user.role != "consultant":
            messages.error(request, "You are not allowed to access this page.")
            return redirect("dashboard_redirect")
        return view_func(request, *args, **kwargs)
    return _wrapped
