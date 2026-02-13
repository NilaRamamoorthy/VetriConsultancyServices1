from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CustomUser, CandidateProfile, ConsultantProfile

@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        if instance.role == 'candidate':
            CandidateProfile.objects.create(user=instance)
        elif instance.role == 'consultant':
            ConsultantProfile.objects.create(user=instance)
