from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from applications.models import Application
from candidates.models import Candidate
from jobs.models import Job


class ApplicationAssistanceTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="assistant-user", password="test-password-123"
        )
        self.client = APIClient()
        self.client.force_authenticate(user)
        candidate = Candidate.objects.get(user=user)
        job = Job.objects.create(
            title="Public role",
            company="Example Co",
            description="A public role.",
            url="https://example.com/jobs/public-role",
            created_by=user,
        )
        self.application = Application.objects.create(
            candidate=candidate,
            job=job,
            status=Application.Status.READY_FOR_REVIEW,
        )

    def test_assistance_requires_approval(self):
        response = self.client.post(f"/api/applications/{self.application.id}/assist/")

        self.assertEqual(response.status_code, 400)
        self.assertIn("Approve", response.data["detail"])

    @patch("applications.views.ApplicationAssistant.open_for_manual_submission")
    def test_approved_application_opens_listing_without_submitting(self, open_listing):
        self.application.status = Application.Status.APPROVED
        self.application.save(update_fields=["status"])
        open_listing.return_value = {
            "opened": True,
            "manual_submission_required": True,
            "warning": "Review and submit manually.",
            "url": "https://example.com/jobs/public-role",
            "title": "Public role",
        }

        response = self.client.post(f"/api/applications/{self.application.id}/assist/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["manual_submission_required"])
        open_listing.assert_called_once()
