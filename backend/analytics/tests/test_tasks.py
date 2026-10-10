from django.test import SimpleTestCase
from celery import current_app


class CeleryTaskRegistrationTests(SimpleTestCase):
    def test_long_running_tasks_are_registered(self):
        self.assertIn("resumes.parse_resume", current_app.tasks)
        self.assertIn("matching.calculate_job_match", current_app.tasks)
        self.assertIn("applications.prepare_application", current_app.tasks)
