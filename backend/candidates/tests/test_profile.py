from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from candidates.models import Candidate, CandidateSkill

User = get_user_model()


class CandidateProfileAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="candidate1",
            email="candidate1@example.com",
            password="StrongPass123!",
            first_name="Cand",
            last_name="Idate",
        )
        self.candidate = Candidate.objects.get(user=self.user)

    def test_get_profile_requires_auth(self):
        response = self.client.get(reverse("candidate-detail"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_returns_candidate(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("candidate-detail"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["full_name"], "Cand Idate")
        self.assertEqual(response.data["email"], "candidate1@example.com")

    def test_update_profile_and_nested_skills(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "full_name": "Cand Idate",
            "email": "candidate1@example.com",
            "phone": "+1-555-0100",
            "location": "Hyderabad",
            "linkedin_url": "",
            "github_url": "",
            "portfolio_url": "",
            "years_of_experience": "4.0",
            "current_designation": "Developer",
            "current_company": "Acme",
            "skills": [{"skill": "Python", "category": "technical", "proficiency": "advanced"}],
            "experiences": [],
            "education": [],
        }
        response = self.client.put(reverse("candidate-detail"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["location"], "Hyderabad")
        self.assertEqual(CandidateSkill.objects.filter(candidate=self.candidate).count(), 1)

        second_response = self.client.put(
            reverse("candidate-detail"), response.data, format="json"
        )
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)
        self.assertEqual(CandidateSkill.objects.filter(candidate=self.candidate).count(), 1)
