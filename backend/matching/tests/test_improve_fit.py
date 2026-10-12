from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from candidates.models import Candidate, CandidateSkill
from jobs.models import Job, JobPreference
from matching.models import JobMatch
from matching.scoring import calculate_match

User = get_user_model()


class ImproveFitTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("learner", "l@example.com", "pass12345!")
        self.client.force_authenticate(self.user)
        self.candidate = Candidate.objects.get(user=self.user)
        CandidateSkill.objects.create(candidate=self.candidate, skill="Python")
        self.job = Job.objects.create(
            title="Full Stack Developer", company="Acme", description="Python, React, SQL and Docker.",
            skills=["Python", "React", "SQL", "Docker"],
        )
        preference, _ = JobPreference.objects.get_or_create(candidate=self.candidate)
        result = calculate_match(self.candidate, self.job, preference, semantic_scorer=lambda *_: Decimal("60"))
        self.match = JobMatch.objects.create(candidate=self.candidate, job=self.job, **result)

    def test_improve_lists_missing_skills_gain_and_resources(self):
        data = self.client.get(f"/api/matches/{self.match.id}/improve/").data
        skills = {item["skill"]: item for item in data["missing"]}
        self.assertEqual(set(skills), {"React", "SQL", "Docker"})
        self.assertEqual(skills["React"]["gain"], Decimal("8.75"))  # 35% weight / 4 job skills
        names = [r["name"] for r in skills["React"]["resources"]]
        self.assertEqual(names[0], "Official guide")
        self.assertIn("https://react.dev/learn", [r["url"] for r in skills["React"]["resources"]])
        self.assertIn("YouTube", names)
        self.assertEqual(data["potential_score"], min(Decimal("100"), self.match.overall_score + Decimal("26.25")))

    def test_learned_skill_raises_score_by_the_promised_gain(self):
        before = self.match.overall_score
        gain = self.client.get(f"/api/matches/{self.match.id}/improve/").data["missing"][0]["gain"]
        response = self.client.post(f"/api/matches/{self.match.id}/learned/", {"skill": "React"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Decimal(response.data["match"]["overall_score"]), before + gain)
        self.assertIn("React", response.data["match"]["matched_skills"])
        self.assertNotIn("React", [item["skill"] for item in response.data["improve"]["missing"]])
        self.assertTrue(CandidateSkill.objects.filter(candidate=self.candidate, skill__iexact="react").exists())
        # Adding it twice doesn't duplicate the skill.
        self.client.post(f"/api/matches/{self.match.id}/learned/", {"skill": "react"}, format="json")
        self.assertEqual(CandidateSkill.objects.filter(candidate=self.candidate, skill__iexact="react").count(), 1)

    def test_other_users_cannot_see_or_change_the_match(self):
        other = User.objects.create_user("other", "o@example.com", "pass12345!")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/matches/{self.match.id}/improve/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/matches/{self.match.id}/learned/", {"skill": "React"}, format="json").status_code, 404)

    def test_breakdown_explains_score_even_with_no_missing_skills(self):
        for skill in ("React", "SQL", "Docker"):
            CandidateSkill.objects.create(candidate=self.candidate, skill=skill)
        preference = JobPreference.objects.get(candidate=self.candidate)
        preference.preferred_locations = ["Hyderabad"]
        preference.save()
        self.job.location = "Bangalore"
        self.job.experience_required = "3+ years"
        self.job.save()
        self.candidate.years_of_experience = Decimal("1.0")
        self.candidate.save()
        result = calculate_match(self.candidate, self.job, preference, semantic_scorer=lambda *_: Decimal("60"))
        JobMatch.objects.filter(pk=self.match.pk).update(**result)

        data = self.client.get(f"/api/matches/{self.match.id}/improve/").data
        self.assertEqual(data["missing"], [])
        factors = {item["key"]: item for item in data["factors"]}
        self.assertEqual(set(factors), {"skill_score", "experience_score", "location_score", "salary_score", "semantic_score"})
        self.assertEqual(factors["skill_score"]["points_lost"], Decimal("0.0"))
        self.assertEqual(factors["location_score"]["points_lost"], Decimal("15.0"))  # 15% weight, scored 0
        self.assertIn("Bangalore", factors["location_score"]["tip"])
        self.assertIn("Hyderabad", factors["location_score"]["tip"])
        self.assertIn("3 years", factors["experience_score"]["tip"])
        self.assertIn("1 year", factors["experience_score"]["tip"])
        self.assertEqual(factors["semantic_score"]["points_lost"], Decimal("8.0"))  # 20% x (100 - 60)
        lost = [item["points_lost"] for item in data["factors"]]
        self.assertEqual(lost, sorted(lost, reverse=True))  # biggest gap first
