from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from jobs.models import Job, JobPreference


class JobApiTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="job-user", password="test-password-123"
        )
        self.other_user = user_model.objects.create_user(
            username="other-user", password="test-password-123"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_preferences_are_created_for_authenticated_candidate(self):
        response = self.client.get("/api/jobs/preferences/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["remote_preference"], "any")
        self.assertTrue(JobPreference.objects.filter(candidate__user=self.user).exists())

    def test_user_provided_job_is_created_and_returned(self):
        payload = {
            "title": "Backend Engineer",
            "company": "Example Labs",
            "description": "Build Django APIs.",
            "location": "Hyderabad",
            "remote": True,
            "url": "https://example.com/jobs/backend-engineer",
            "skills": ["Python", "Django"],
        }

        response = self.client.post("/api/jobs/", payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["title"], payload["title"])
        self.assertEqual(response.data["source"], Job.Source.USER_PROVIDED)
        self.assertIsNotNone(response.data["id"])
        self.assertTrue(Job.objects.filter(created_by=self.user).exists())

    def test_job_list_does_not_expose_another_users_job(self):
        Job.objects.create(
            title="Private role",
            company="Private company",
            description="Private description",
            created_by=self.other_user,
        )
        Job.objects.create(
            title="Mine",
            company="My company",
            description="My description",
            created_by=self.user,
        )

        response = self.client.get("/api/jobs/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Mine")
