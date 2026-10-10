from django.db import models

from candidates.models import Candidate
from jobs.models import Job
from resumes.models import Resume


class Application(models.Model):
    class Status(models.TextChoices):
        SAVED = "saved", "Saved"
        PREPARING = "preparing", "Preparing"
        READY_FOR_REVIEW = "ready_for_review", "Ready for review"
        APPROVED = "approved", "Approved"
        APPLIED = "applied", "Applied"
        UNDER_REVIEW = "under_review", "Under review"
        INTERVIEW = "interview", "Interview"
        REJECTED = "rejected", "Rejected"
        SELECTED = "selected", "Selected"

    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="applications"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    resume = models.ForeignKey(
        Resume, on_delete=models.SET_NULL, null=True, blank=True, related_name="applications"
    )
    resume_version = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.SAVED)
    cover_letter = models.TextField(blank=True)
    preparation_data = models.JSONField(default=dict, blank=True)
    preparation_error = models.TextField(blank=True)
    source = models.CharField(max_length=64, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.candidate} - {self.job}"


class ApplicationQuestion(models.Model):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="questions"
    )
    question = models.TextField()
    generated_answer = models.TextField(blank=True)
    candidate_answer = models.TextField(blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.question[:80]
