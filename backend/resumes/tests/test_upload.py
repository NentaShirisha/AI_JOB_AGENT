from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from docx import Document
from rest_framework.test import APIClient

from resumes.models import Resume


class ResumeUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        user_model = get_user_model()
        user = user_model.objects.create_user(
            username="resume-user",
            email="resume@example.com",
            password="test-password-123",
        )
        self.client.force_authenticate(user=user)

    def test_docx_upload_extracts_text_and_keeps_file_readable(self):
        document = Document()
        document.add_paragraph("Jordan Lee")
        document.add_paragraph("Python developer with Django and REST API experience.")
        buffer = BytesIO()
        document.save(buffer)
        upload = SimpleUploadedFile(
            "jordan-resume.docx",
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post("/api/resumes/upload/", {"file": upload}, format="multipart")

            self.assertEqual(response.status_code, 201)
            resume = Resume.objects.get()
            self.assertTrue(resume.text_extracted)
            self.assertIn("Jordan Lee", resume.extracted_text)
            with resume.file.open("rb") as stored_file:
                self.assertEqual(stored_file.read(2), b"PK")
