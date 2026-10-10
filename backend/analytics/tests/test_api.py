from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from applications.models import Application
from candidates.models import Candidate
from jobs.models import Job
from matching.models import JobMatch


class AnalyticsApiTests(TestCase):
    def test_analytics_is_candidate_scoped_and_calculates_rates(self):
        user = get_user_model().objects.create_user(
            username="analytics-user", password="test-password-123"
        )
        candidate = Candidate.objects.get(user=user)
        job = Job.objects.create(
            title="Analytics role", company="Metrics Co", description="Track metrics.", created_by=user
        )
        JobMatch.objects.create(
            candidate=candidate, job=job, skill_score=80, experience_score=80,
            location_score=80, salary_score=80, semantic_score=80, overall_score=80,
            explanation="Strong match.",
        )
        Application.objects.create(candidate=candidate, job=job, status=Application.Status.INTERVIEW)
        client = APIClient()
        client.force_authenticate(user)

        response = client.get("/api/analytics/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["jobs_matched"], 1)
        self.assertEqual(response.data["high_matches"], 1)
        self.assertEqual(response.data["applications_submitted"], 1)
        self.assertEqual(response.data["interviews"], 1)
        self.assertEqual(response.data["response_rate"], 100.0)
        self.assertEqual(response.data["interview_rate"], 100.0)
