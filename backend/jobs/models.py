from django.conf import settings
from django.db import models

from candidates.models import Candidate


class JobPreference(models.Model):
    class RemotePreference(models.TextChoices):
        ANY = "any", "Any"
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"
        ONSITE = "onsite", "On-site"

    candidate = models.OneToOneField(
        Candidate, on_delete=models.CASCADE, related_name="job_preference"
    )
    preferred_roles = models.JSONField(default=list, blank=True)
    preferred_locations = models.JSONField(default=list, blank=True)
    remote_preference = models.CharField(
        max_length=16, choices=RemotePreference.choices, default=RemotePreference.ANY
    )
    minimum_salary = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    maximum_salary = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    minimum_experience = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True
    )
    maximum_experience = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True
    )
    preferred_skills = models.JSONField(default=list, blank=True)
    excluded_companies = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Job preferences for {self.candidate}"


class Job(models.Model):
    class Source(models.TextChoices):
        USER_PROVIDED = "user_provided", "User provided"
        COMPANY_CAREER = "company_career", "Company career page"
        AUTHORIZED_ATS = "authorized_ats", "Authorized ATS"
        PUBLIC_FEED = "public_feed", "Public job feed"

    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    description = models.TextField()
    location = models.CharField(max_length=255, blank=True)
    salary_min = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    salary_max = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    experience_required = models.CharField(max_length=255, blank=True)
    remote = models.BooleanField(default=False)
    url = models.URLField(max_length=1000, blank=True)
    source = models.CharField(
        max_length=32, choices=Source.choices, default=Source.USER_PROVIDED
    )
    provider = models.CharField(max_length=64, blank=True)
    publisher = models.CharField(max_length=128, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    skills = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="provided_jobs",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["source", "created_at"]),
            models.Index(fields=["company", "title"]),
        ]

    def __str__(self):
        return f"{self.title} at {self.company}"


class SavedJob(models.Model):
    """A job the user chose to keep (the Saved jobs page). Jobs themselves are shared."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_jobs")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "job"], name="unique_saved_job_per_user")]

    def __str__(self):
        return f"{self.user} saved {self.job}"
