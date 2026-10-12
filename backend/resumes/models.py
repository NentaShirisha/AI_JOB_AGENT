from django.db import models

from candidates.models import Candidate

from .storage import resume_upload_path


class Resume(models.Model):
    class ParseStatus(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        PARSING = "parsing", "Parsing"
        PARSED = "parsed", "Parsed"
        FAILED = "failed", "Failed"

    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="resumes"
    )
    file = models.FileField(upload_to=resume_upload_path)
    original_filename = models.CharField(max_length=255)
    extracted_text = models.TextField(blank=True)
    parsed_data = models.JSONField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    text_extracted = models.BooleanField(default=False)
    extraction_warning = models.TextField(blank=True)
    extraction_error = models.TextField(blank=True)
    parse_status = models.CharField(
        max_length=32,
        choices=ParseStatus.choices,
        default=ParseStatus.NOT_STARTED,
    )
    parse_error = models.TextField(blank=True)
    # Latest "jobs that fit this resume" search, so results survive leaving the page.
    last_job_search = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("candidate", "version")

    def __str__(self):
        return f"{self.original_filename} (v{self.version})"
