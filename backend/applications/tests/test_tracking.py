from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase
from rest_framework.test import APIClient

from applications.models import Application
from candidates.models import Candidate
from jobs.models import Job
from resumes.models import Resume


class ApplicationTrackingTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="tracking-user", password="test-password-123"
        )
        self.client = APIClient()
        self.client.force_authenticate(user)
        candidate = Candidate.objects.get(user=user)
        self.job = Job.objects.create(
            title="Tracking Engineer", company="Track Co", description="Track work.", created_by=user
        )
        resume = Resume(
            candidate=candidate,
            original_filename="resume.docx",
            extracted_text="Backend engineer resume text.",
            version=1,
            text_extracted=True,
            parse_status=Resume.ParseStatus.PARSED,
        )
        resume.file.save("tracking-resume.docx", ContentFile(b"resume"), save=True)
        self.application = Application.objects.create(
            candidate=candidate, job=self.job, resume=resume, status=Application.Status.READY_FOR_REVIEW
        )

    def test_status_update_sets_applied_timestamp_and_filter_works(self):
        response = self.client.put(
            f"/api/applications/{self.application.id}/",
            {"status": Application.Status.APPLIED, "notes": "Submitted manually."},
            format="json",
        )
        filtered = self.client.get("/api/applications/?status=applied&search=Tracking")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], Application.Status.APPLIED)
        self.assertIsNotNone(response.data["applied_at"])
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data["count"], 1)
