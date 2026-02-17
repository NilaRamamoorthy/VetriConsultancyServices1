from django.utils import timezone
from .models import MockInterview

# ----------------------
# Count mock interviews used this month
# ----------------------
def mock_interviews_used_this_month(user):
    start = MockInterview.month_start(timezone.now())
    return MockInterview.objects.filter(candidate=user, created_at__gte=start).count()



