from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from jobs.discovery import GreenhouseSource


class JobDiscoveryTests(TestCase):
    def test_greenhouse_payload_maps_to_jobs(self):
        source = GreenhouseSource()
        with patch.object(source, "fetch_json", return_value={"jobs": [{
            "title": "Python Engineer",
            "content": "Build APIs.",
            "location": {"name": "Remote"},
            "absolute_url": "https://boards.greenhouse.io/example/jobs/1",
            "updated_at": "2026-10-07T00:00:00Z",
        }]}):
            jobs = source.discover("https://boards.greenhouse.io/example")

        self.assertEqual(jobs[0]["title"], "Python Engineer")
        self.assertTrue(jobs[0]["remote"])
        self.assertEqual(jobs[0]["url"], "https://boards.greenhouse.io/example/jobs/1")

    @patch("jobs.views.calculate_job_match_task.apply_async")
    @patch("jobs.views.import_public_jobs")
    def test_discovery_endpoint_imports_and_queues_matching(self, import_jobs, apply_async):
        user = get_user_model().objects.create_user(username="source-user")
        import_jobs.return_value = {"source": "greenhouse", "imported": 2, "job_ids": [1, 2]}
        client = APIClient()
        client.force_authenticate(user)

        response = client.post("/api/jobs/discover/", {
            "source": "greenhouse",
            "identifier": "example",
        }, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data, {"found": 2, "imported": 2, "matching": "queued"})
        self.assertEqual(apply_async.call_count, 2)

    @patch("jobs.views.import_public_jobs")
    def test_discovery_endpoint_reports_missing_board(self, import_jobs):
        from jobs.discovery import JobDiscoveryError

        user = get_user_model().objects.create_user(username="source-user")
        import_jobs.side_effect = JobDiscoveryError("Could not reach public job source: HTTP Error 404: Not Found")
        client = APIClient()
        client.force_authenticate(user)

        response = client.post("/api/jobs/discover/", {"source": "lever", "identifier": "stripe"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("not found", response.data["detail"])
