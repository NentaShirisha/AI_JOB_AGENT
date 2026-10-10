from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from candidates.models import Candidate
from jobs.models import Job, JobPreference

from matching.models import JobMatch


class RecommendationApiTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="recommendation-user", password="test-password-123"
        )
        self.client = APIClient()
        self.client.force_authenticate(user)
        candidate = Candidate.objects.get(user=user)
        self.preference = JobPreference.objects.create(
            candidate=candidate, excluded_companies=["Excluded Co"]
        )
        self.good_job = Job.objects.create(
            title="Python Engineer",
            company="Good Co",
            description="Build Python systems.",
            location="Remote",
            remote=True,
            skills=["Python"],
            created_by=user,
        )
        self.excluded_job = Job.objects.create(
            title="Senior Python Engineer",
            company="Excluded Co",
            description="Build Python systems.",
            skills=["Python"],
            created_by=user,
        )
        JobMatch.objects.create(
            candidate=candidate,
            job=self.good_job,
            skill_score=90,
            experience_score=90,
            location_score=90,
            salary_score=90,
            semantic_score=90,
            overall_score=90,
            explanation="Strong match.",
            matched_skills=["Python"],
        )
        JobMatch.objects.create(
            candidate=candidate,
            job=self.excluded_job,
            skill_score=100,
            experience_score=100,
            location_score=100,
            salary_score=100,
            semantic_score=100,
            overall_score=100,
            explanation="Excluded company.",
        )

    def test_recommendations_apply_threshold_and_excluded_companies(self):
        response = self.client.get("/api/recommendations/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        result = response.data["results"][0]
        self.assertEqual(result["job_title"], "Python Engineer")
        self.assertEqual(result["job_remote"], True)
        self.assertEqual(result["job_skills"], ["Python"])

    def test_recommendations_support_score_and_remote_filters(self):
        response = self.client.get("/api/recommendations/?min_score=95&remote=true")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
