from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from candidates.models import Candidate, CandidateSkill
from jobs.models import Job, JobPreference

from matching.models import JobMatch
from matching.scoring import calculate_match


class MatchingTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="match-user", password="test-password-123"
        )
        self.candidate = Candidate.objects.get(user=self.user)
        self.candidate.location = "Hyderabad"
        self.candidate.years_of_experience = 4
        self.candidate.save(update_fields=["location", "years_of_experience"])
        CandidateSkill.objects.create(candidate=self.candidate, skill="Python")
        CandidateSkill.objects.create(candidate=self.candidate, skill="Django")
        self.preference = JobPreference.objects.create(
            candidate=self.candidate,
            preferred_locations=["Hyderabad"],
            minimum_salary=Decimal("80000"),
        )
        self.job = Job.objects.create(
            title="Backend Engineer",
            company="Example Labs",
            description="Build Python and Django services.",
            location="Hyderabad",
            salary_min=90000,
            salary_max=110000,
            experience_required="3+ years",
            skills=["Python", "Django", "Docker"],
            created_by=self.user,
        )

    def test_hybrid_score_uses_requested_weights_and_skill_breakdown(self):
        result = calculate_match(
            self.candidate,
            self.job,
            self.preference,
            semantic_scorer=lambda candidate, job: Decimal("50.00"),
        )

        self.assertEqual(result["skill_score"], Decimal("66.67"))
        self.assertEqual(result["experience_score"], Decimal("100.00"))
        self.assertEqual(result["location_score"], Decimal("100.00"))
        self.assertEqual(result["salary_score"], Decimal("100.00"))
        self.assertEqual(result["semantic_score"], Decimal("50.00"))
        self.assertEqual(result["overall_score"], Decimal("78.33"))
        self.assertEqual(result["matched_skills"], ["Django", "Python"])
        self.assertEqual(result["missing_skills"], ["Docker"])

    @patch("matching.views.calculate_match")
    def test_match_endpoint_persists_and_updates_match(self, calculate_mock):
        calculate_mock.return_value = {
            "skill_score": Decimal("100.00"),
            "experience_score": Decimal("100.00"),
            "location_score": Decimal("100.00"),
            "salary_score": Decimal("100.00"),
            "semantic_score": Decimal("100.00"),
            "overall_score": Decimal("100.00"),
            "explanation": "Perfect match.",
            "matched_skills": ["Python"],
            "missing_skills": [],
        }
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.post(f"/api/matches/jobs/{self.job.id}/")
        repeat = client.post(f"/api/matches/jobs/{self.job.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["overall_score"], "100.00")
        self.assertEqual(repeat.status_code, 200)
        self.assertEqual(JobMatch.objects.filter(candidate=self.candidate, job=self.job).count(), 1)

    def test_match_list_is_private_to_candidate(self):
        JobMatch.objects.create(
            candidate=self.candidate,
            job=self.job,
            skill_score=10,
            experience_score=10,
            location_score=10,
            salary_score=10,
            semantic_score=10,
            overall_score=10,
            explanation="Test",
        )
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.get("/api/matches/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
