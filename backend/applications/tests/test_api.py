from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase
from rest_framework.test import APIClient

from candidates.models import Candidate
from jobs.models import Job
from resumes.models import Resume

from applications.models import Application


class ApplicationApiTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="application-user", password="test-password-123"
        )
        self.client = APIClient()
        self.client.force_authenticate(user)
        candidate = Candidate.objects.get(user=user)
        self.job = Job.objects.create(
            title="Django Engineer",
            company="Example Labs",
            description="Build Django APIs.",
            skills=["Python", "Django"],
            created_by=user,
        )
        self.resume = Resume(
            candidate=candidate,
            original_filename="resume.docx",
            extracted_text="Python Django engineer with API experience.",
            parsed_data={"skills": ["Python", "Django"]},
            version=1,
            text_extracted=True,
            parse_status=Resume.ParseStatus.PARSED,
        )
        self.resume.file.save("resume.docx", ContentFile(b"resume"), save=True)
        cv_patch = patch("applications.views.CVGenerator.generate", return_value={"name": "Test", "skills": []})
        cv_patch.start()
        self.addCleanup(cv_patch.stop)

    @patch("applications.views.ApplicationGenerator.generate")
    def test_prepare_persists_grounded_draft_and_questions(self, generate):
        generate.return_value = {
            "cover_letter": "I am interested in the Django Engineer role.",
            "resume_suggestions": ["Highlight Django API work."],
            "relevant_projects": ["Resume project only"],
            "skills_to_highlight": ["Python", "Django"],
            "answers": [{"question": "Why this role?", "generated_answer": "My Django experience is relevant."}],
        }

        response = self.client.post(
            "/api/applications/prepare/",
            {"job_id": self.job.id, "questions": ["Why this role?"]},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], Application.Status.READY_FOR_REVIEW)
        self.assertEqual(response.data["questions"][0]["generated_answer"], "My Django experience is relevant.")
        self.assertEqual(Application.objects.get().resume_version, 1)

    @patch("applications.views.ApplicationGenerator.generate")
    def test_candidate_can_edit_and_approve_prepared_application(self, generate):
        generate.return_value = {
            "cover_letter": "Draft letter.",
            "resume_suggestions": [],
            "relevant_projects": [],
            "skills_to_highlight": [],
            "answers": [{"question": "Why?", "generated_answer": "Review me."}],
        }
        prepared = self.client.post(
            "/api/applications/prepare/",
            {"job_id": self.job.id},
            format="json",
        )
        application_id = prepared.data["id"]
        question_id = prepared.data["questions"][0]["id"]

        edited = self.client.put(
            f"/api/applications/{application_id}/",
            {
                "cover_letter": "Candidate-edited letter.",
                "questions": [{"id": question_id, "candidate_answer": "My final answer.", "approved": True}],
            },
            format="json",
        )
        approved = self.client.post(f"/api/applications/{application_id}/approve/")

        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.data["cover_letter"], "Candidate-edited letter.")
        self.assertEqual(edited.data["questions"][0]["candidate_answer"], "My final answer.")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.data["status"], Application.Status.APPROVED)
