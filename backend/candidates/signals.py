from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Candidate

User = get_user_model()


@receiver(post_save, sender=User)
def create_candidate_profile(sender, instance, created, **kwargs):
    if created:
        full_name = f"{instance.first_name} {instance.last_name}".strip()
        Candidate.objects.create(
            user=instance,
            full_name=full_name or instance.username,
            email=instance.email or "",
        )
