from rest_framework import serializers

from .models import JobMatch


class JobMatchSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)
    job_description = serializers.CharField(source="job.description", read_only=True)
    job_location = serializers.CharField(source="job.location", read_only=True)
    job_url = serializers.CharField(source="job.url", read_only=True)
    job_remote = serializers.BooleanField(source="job.remote", read_only=True)
    job_skills = serializers.ListField(source="job.skills", read_only=True)
    job_provider = serializers.CharField(source="job.provider", read_only=True)
    job_publisher = serializers.CharField(source="job.publisher", read_only=True)
    job_posted_at = serializers.DateTimeField(source="job.posted_at", read_only=True)
    job_salary_min = serializers.DecimalField(source="job.salary_min", max_digits=12, decimal_places=2, read_only=True)
    job_salary_max = serializers.DecimalField(source="job.salary_max", max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = JobMatch
        fields = (
            "id",
            "job",
            "job_title",
            "company",
            "job_description",
            "job_location",
            "job_url",
            "job_remote",
            "job_skills",
            "job_provider",
            "job_publisher",
            "job_posted_at",
            "job_salary_min",
            "job_salary_max",
            "skill_score",
            "experience_score",
            "location_score",
            "salary_score",
            "semantic_score",
            "overall_score",
            "explanation",
            "matched_skills",
            "missing_skills",
            "created_at",
            "updated_at",
        )
