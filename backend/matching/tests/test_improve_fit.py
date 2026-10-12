from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from candidates.models import Candidate, CandidateSkill
from jobs.models import Job, JobPreference
from matching.models import JobMatch
from matching.scoring import calculate_match

User = get_user_model()
PLATFORMS = ["freeCodeCamp", "YouTube", "Coursera", "Udemy", "LinkedIn Learning"]


class ImproveSkillsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("learner", "l@example.com", "pass12345!")
        self.client.force_authenticate(self.user)
        self.candidate = Candidate.objects.get(user=self.user)
        CandidateSkill.objects.create(candidate=self.candidate, skill="Python")
        self.preference, _ = JobPreference.objects.get_or_create(candidate=self.candidate)

    def match_for(self, skills):
        job = Job.objects.create(title="Full Stack Developer", company="Acme", description="d", skills=skills)
        result = calculate_match(self.candidate, job, self.preference, semantic_scorer=lambda *_: Decimal("60"))
        return JobMatch.objects.create(candidate=self.candidate, job=job, **result)

    def test_missing_skills_come_with_learning_platform_links_only(self):
        match = self.match_for(["Python", "React", "SQL"])
        data = self.client.get(f"/api/matches/{match.id}/improve/").data
        self.assertTrue(data["missing"])
        self.assertEqual([item["skill"] for item in data["skills"]], ["React", "SQL"])
        resources = data["skills"][0]["resources"]
        self.assertEqual([r["name"] for r in resources], PLATFORMS)
        self.assertIn("React", resources[0]["url"])
        self.assertNotIn("gain", data["skills"][0])

    def test_shown_even_when_nothing_is_missing(self):
        match = self.match_for(["Python"])
        data = self.client.get(f"/api/matches/{match.id}/improve/").data
        self.assertFalse(data["missing"])
        self.assertEqual([item["skill"] for item in data["skills"]], ["Python"])

    def test_job_without_listed_skills_uses_its_title(self):
        match = self.match_for([])
        data = self.client.get(f"/api/matches/{match.id}/improve/").data
        self.assertEqual([item["skill"] for item in data["skills"]], ["Full Stack Developer"])

    def test_other_users_cannot_see_it(self):
        match = self.match_for(["Python", "React"])
        self.client.force_authenticate(User.objects.create_user("other", "o@example.com", "pass12345!"))
        self.assertEqual(self.client.get(f"/api/matches/{match.id}/improve/").status_code, 404)
