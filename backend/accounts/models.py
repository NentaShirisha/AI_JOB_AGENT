from django.conf import settings
from django.db import models


class GoogleAccount(models.Model):
    """Links a user to their Google identity ("sub" never changes, even if the email does)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="google_account")
    sub = models.CharField(max_length=255, unique=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} (Google)"
