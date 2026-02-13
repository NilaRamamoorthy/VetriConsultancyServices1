from django.db.models.signals import post_save
from django.dispatch import receiver
from users.models import CustomUser
from .models import UserSubscription, Plan

@receiver(post_save, sender=CustomUser)
def assign_default_plan(sender, instance, created, **kwargs):
    if created and instance.role == "candidate":
        free_plan = Plan.objects.filter(name="free").first()
        if free_plan:
            UserSubscription.objects.get_or_create(user=instance, defaults={"plan": free_plan})

