from django.db import models

from candidates.models import Candidate
from jobs.models import Job


class JobMatch(models.Model):
    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="job_matches"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="matches")
    skill_score = models.DecimalField(max_digits=5, decimal_places=2)
    experience_score = models.DecimalField(max_digits=5, decimal_places=2)
    location_score = models.DecimalField(max_digits=5, decimal_places=2)
    salary_score = models.DecimalField(max_digits=5, decimal_places=2)
    semantic_score = models.DecimalField(max_digits=5, decimal_places=2)
    overall_score = models.DecimalField(max_digits=5, decimal_places=2)
    explanation = models.TextField()
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-overall_score", "-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "job"], name="unique_candidate_job_match"
            )
        ]

    def __str__(self):
        return f"{self.candidate} - {self.job}: {self.overall_score}%"
