from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from jobs.models import Job

User = get_user_model()


class SavedJobsTests(APITestCase):
    def setUp(self):
        self.me = User.objects.create_user("me", "me@example.com", "pass12345!")
        self.other = User.objects.create_user("other", "other@example.com", "pass12345!")
        self.public = [
            Job.objects.create(title=f"Public job {n}", company="Feed Co", description="d", url=f"https://feed/{n}")
            for n in range(3)
        ]
        self.client.force_authenticate(self.me)

    def titles(self, response):
        return [job["title"] for job in response.data["results"]]

    def test_saved_jobs_start_empty_even_when_public_jobs_exist(self):
        response = self.client.get("/api/jobs/saved/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titles(response), [])

    def test_save_list_and_remove(self):
        self.assertEqual(self.client.post(f"/api/jobs/{self.public[0].id}/save/").status_code, 201)
        self.assertEqual(self.client.post(f"/api/jobs/{self.public[2].id}/save/").status_code, 201)
        self.assertEqual(self.client.post(f"/api/jobs/{self.public[2].id}/save/").status_code, 200)  # idempotent
        self.assertEqual(self.titles(self.client.get("/api/jobs/saved/")), ["Public job 2", "Public job 0"])
        self.assertEqual(sorted(self.client.get("/api/jobs/saved/ids/").data), sorted([self.public[0].id, self.public[2].id]))

        self.assertEqual(self.client.delete(f"/api/jobs/{self.public[2].id}/save/").status_code, 204)
        self.assertEqual(self.titles(self.client.get("/api/jobs/saved/")), ["Public job 0"])

    def test_saves_are_private_and_not_duplicated(self):
        self.client.post(f"/api/jobs/{self.public[1].id}/save/")
        self.client.force_authenticate(self.other)
        self.assertEqual(self.titles(self.client.get("/api/jobs/saved/")), [])
        self.client.post(f"/api/jobs/{self.public[1].id}/save/")
        self.client.force_authenticate(self.me)
        self.assertEqual(self.titles(self.client.get("/api/jobs/saved/")), ["Public job 1"])

    def test_job_added_by_hand_is_saved_automatically(self):
        self.client.post("/api/jobs/", {"title": "My own find", "company": "Acme", "description": "Found it myself."}, format="json")
        self.assertEqual(self.titles(self.client.get("/api/jobs/saved/")), ["My own find"])

    def test_cannot_save_another_users_private_job(self):
        private = Job.objects.create(title="Theirs", company="X", description="d", created_by=self.other)
        self.assertEqual(self.client.post(f"/api/jobs/{private.id}/save/").status_code, 404)
