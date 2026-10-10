from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from jobs.models import Job


class SimilarJobsTests(TestCase):
    def test_similar_jobs_share_skills_and_exclude_source_job(self):
        user = get_user_model().objects.create_user(username="similar-user")
        source = Job.objects.create(
            title="Python Backend Engineer",
            company="Example",
            description="Build APIs.",
            skills=["Python", "Django"],
            created_by=user,
        )
        similar = Job.objects.create(
            title="Django API Developer",
            company="Another",
            description="Build services.",
            skills=["Django", "Python"],
            created_by=user,
        )
        Job.objects.create(
            title="Graphic Designer",
            company="Design Co",
            description="Create visuals.",
            skills=["Illustrator"],
            created_by=user,
        )
        client = APIClient()
        client.force_authenticate(user)

        response = client.get(f"/api/jobs/{source.id}/similar/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], similar.id)
