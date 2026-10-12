from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import GoogleAccount
from candidates.models import Candidate
from jobs.models import Job, SavedJob

User = get_user_model()


class DeleteAccountTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver", email="leaver@example.com", password="StrongPass123!")
        GoogleAccount.objects.create(user=self.user, sub="google-123", email="leaver@example.com")
        self.public_job = Job.objects.create(title="Data Analyst", company="Acme", description="SQL")
        self.own_job = Job.objects.create(title="My job", company="Mine", description="x", created_by=self.user)
        SavedJob.objects.create(user=self.user, job=self.public_job)
        self.client.force_authenticate(user=self.user)

    def test_requires_typed_confirmation(self):
        response = self.client.delete(reverse("auth-me"), {"confirm": "yes"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_deletes_user_and_all_their_data(self):
        response = self.client.delete(reverse("auth-me"), {"confirm": "DELETE"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Candidate.objects.filter(user_id=self.user.pk).exists())
        self.assertFalse(GoogleAccount.objects.exists())
        self.assertFalse(SavedJob.objects.exists())
        self.assertFalse(Job.objects.filter(pk=self.own_job.pk).exists())
        self.assertTrue(Job.objects.filter(pk=self.public_job.pk).exists())  # shared listings stay

    def test_same_email_can_sign_up_again(self):
        self.client.delete(reverse("auth-me"), {"confirm": "DELETE"}, format="json")
        self.client.force_authenticate(user=None)
        response = self.client.post(
            reverse("auth-register"),
            {"username": "leaver", "email": "leaver@example.com", "password": "StrongPass123!", "password_confirm": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_requires_sign_in(self):
        self.client.force_authenticate(user=None)
        response = self.client.delete(reverse("auth-me"), {"confirm": "DELETE"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
