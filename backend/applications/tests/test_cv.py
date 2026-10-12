from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from ai.cv_generator import CVGenerator, build_cv
from ai.exceptions import AIServiceError
from applications.cv_export import normalize_cv, to_docx, to_pdf
from applications.models import Application
from candidates.models import Candidate
from jobs.models import Job
from resumes.models import Resume

PARSED = {
    "personal_information": {
        "name": "Asha Rao", "email": "asha@example.com", "phone": "+91 90000 00000",
        "location": "Hyderabad", "linkedin": "linkedin.com/in/asha", "github": None, "portfolio": None,
    },
    "summary": "Developer.",
    "skills": ["Languages: Python, SQL", "Excel", "React"],
    "experience": [
        {"company": "Acme", "designation": "Data Analyst", "start_date": "2023-01", "end_date": None,
         "description": ["Built reports"], "technologies": ["Python"]},
        {"company": "Beta", "designation": "Intern", "start_date": "2022-01", "end_date": "2022-06",
         "description": ["Cleaned data"], "technologies": []},
    ],
    "education": [{"degree": "B.Tech", "institution": "RGUKT", "specialization": "CSE", "start_year": "2019", "end_year": "2023"}],
    "certifications": ["AWS Cloud Practitioner"],
    "projects": [
        {"name": "Budget Forecaster", "description": "Forecasts spend", "technologies": ["Python"]},
        {"name": "Chat App", "description": "Realtime chat", "technologies": ["React"]},
    ],
    "achievements": [],
}

TAILORED = {
    "headline": "Financial Data Analyst",
    "summary": "Analyst who builds Python reporting.",
    "skills": ["Excel", "Python", "Kubernetes", "SQL"],  # Kubernetes is NOT in the resume
    "experience": [{"index": 0, "bullets": ["Automated finance reports with Python"]}, {"index": 7, "bullets": ["Invented job"]}],
    "projects": [{"index": 1, "description": "Chat"}, {"index": 0, "description": "Forecasts budgets for FP&A"}, {"index": 9, "description": "Fake"}],
}


class BuildCvTests(SimpleTestCase):
    def test_keeps_facts_and_drops_invented_content(self):
        cv = build_cv(PARSED, TAILORED, "Finance Analyst")
        self.assertEqual(cv["name"], "Asha Rao")
        self.assertEqual(cv["skills"][:3], ["Excel", "Python", "SQL"])
        self.assertNotIn("Kubernetes", cv["skills"])
        self.assertEqual([item["company"] for item in cv["experience"]], ["Acme", "Beta"])
        self.assertEqual(cv["experience"][0]["bullets"], ["Automated finance reports with Python"])
        self.assertEqual(cv["experience"][1]["bullets"], ["Cleaned data"])  # falls back to the resume
        self.assertEqual(cv["experience"][0]["end_date"], "Present")
        self.assertEqual([item["name"] for item in cv["projects"]], ["Chat App", "Budget Forecaster"])
        self.assertEqual(cv["education"][0]["institution"], "RGUKT")
        self.assertEqual(cv["contact"]["email"], "asha@example.com")
        self.assertNotIn("github", cv["contact"])

    def test_generator_uses_client_json(self):
        class FakeClient:
            def generate_json(self, system_prompt, user_prompt):
                self.prompt = user_prompt
                return '{"headline": "Analyst", "summary": "S", "skills": ["SQL"], "experience": [], "projects": []}'

        client = FakeClient()
        cv = CVGenerator(client).generate(PARSED, {"title": "Analyst", "company": "X", "description": "SQL role"})
        self.assertEqual(cv["skills"][0], "SQL")
        self.assertIn('"index": 0', client.prompt)

    def test_exports_produce_real_files(self):
        cv = normalize_cv(build_cv(PARSED, TAILORED, "Finance Analyst"))
        self.assertTrue(to_pdf(cv).startswith(b"%PDF"))
        self.assertTrue(to_docx(cv).startswith(b"PK"))  # .docx is a zip archive

    def test_normalize_rejects_garbage(self):
        with self.assertRaises(ValueError):
            normalize_cv("not a cv")
        with self.assertRaises(ValueError):
            normalize_cv({"name": ""})


class CvApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="cv-user", password="test-password-123")
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        candidate = Candidate.objects.get(user=self.user)
        self.job = Job.objects.create(title="Finance Analyst", company="Acme", description="FP&A, Excel.", created_by=self.user)
        Resume.objects.create(
            candidate=candidate, original_filename="r.pdf", version=1, extracted_text="x" * 50,
            text_extracted=True, parse_status=Resume.ParseStatus.PARSED, parsed_data=PARSED,
        )

    def _prepare(self, cv_side_effect=None):
        letter = {"cover_letter": "Letter", "resume_suggestions": [], "relevant_projects": [], "skills_to_highlight": [], "answers": []}
        with patch("applications.views.ApplicationGenerator.generate", return_value=letter), \
                patch("applications.views.CVGenerator.generate", side_effect=cv_side_effect or (lambda parsed, job: build_cv(parsed, TAILORED, job["title"]))):
            return self.client.post("/api/applications/prepare/", {"job_id": self.job.id}, format="json")

    def test_prepare_returns_cover_letter_and_cv(self):
        response = self._prepare()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["cover_letter"], "Letter")
        self.assertEqual(response.data["preparation_data"]["tailored_cv"]["headline"], "Financial Data Analyst")

    def test_cv_failure_keeps_cover_letter(self):
        def fail(parsed, job):
            raise AIServiceError("rate limit")

        response = self._prepare(cv_side_effect=fail)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["cover_letter"], "Letter")
        self.assertIsNone(response.data["preparation_data"]["tailored_cv"])
        self.assertEqual(response.data["preparation_data"]["cv_error"], "We couldn't write the CV just now. Please try again in a moment.")
        self.assertNotIn("rate limit", str(response.data))

    def test_edit_and_download(self):
        application_id = self._prepare().data["id"]
        cv = Application.objects.get(pk=application_id).preparation_data["tailored_cv"]
        cv["summary"] = "Edited by me."
        saved = self.client.put(f"/api/applications/{application_id}/cv/", {"tailored_cv": cv}, format="json")
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.data["preparation_data"]["tailored_cv"]["summary"], "Edited by me.")

        pdf = self.client.get(f"/api/applications/{application_id}/cv/download/?type=pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertIn("Asha_Rao_Finance_Analyst_CV.pdf", pdf["Content-Disposition"])
        docx = self.client.get(f"/api/applications/{application_id}/cv/download/?type=docx")
        self.assertTrue(docx.content.startswith(b"PK"))

    def test_other_users_cannot_access_cv(self):
        application_id = self._prepare().data["id"]
        other = get_user_model().objects.create_user(username="intruder", password="test-password-123")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/applications/{application_id}/cv/download/?type=pdf").status_code, 404)
