from django.conf import settings
from django.db import models


class Candidate(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="candidate",
    )
    full_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    location = models.CharField(max_length=255, blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    years_of_experience = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True
    )
    current_designation = models.CharField(max_length=255, blank=True)
    current_company = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name or self.user.username


class CandidateSkill(models.Model):
    class Category(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        SOFT = "soft", "Soft"
        TOOL = "tool", "Tool"
        OTHER = "other", "Other"

    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="skills"
    )
    skill = models.CharField(max_length=128)
    category = models.CharField(
        max_length=32, choices=Category.choices, default=Category.TECHNICAL
    )
    proficiency = models.CharField(max_length=64, blank=True)

    class Meta:
        unique_together = ("candidate", "skill")

    def __str__(self):
        return f"{self.skill} ({self.candidate})"


class Experience(models.Model):
    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="experiences"
    )
    company = models.CharField(max_length=255)
    designation = models.CharField(max_length=255)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    technologies = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"{self.designation} @ {self.company}"


class Education(models.Model):
    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="education"
    )
    degree = models.CharField(max_length=255)
    institution = models.CharField(max_length=255)
    specialization = models.CharField(max_length=255, blank=True)
    start_year = models.PositiveIntegerField(null=True, blank=True)
    end_year = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.degree} — {self.institution}"
