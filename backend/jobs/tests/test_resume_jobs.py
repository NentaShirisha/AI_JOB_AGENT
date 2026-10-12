from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from ai.resume_parser import flatten_skills
from candidates.models import Candidate
from jobs.resume_jobs import Listing, build_search_terms, strip_html
from matching.models import JobMatch
from resumes.models import Resume

PARSED = {
    "personal_information": {"name": "Asha", "location": "Hyderabad"},
    "summary": "Python developer building Django APIs and React frontends.",
    "skills": ["Languages: Python, SQL", "Frontend: React.js, Natural Language Processing (NLP, OCR)"],
    "experience": [{"company": "Acme", "designation": "Backend Developer (Intern)", "description": [], "technologies": ["Django"]}],
    "education": [],
    "certifications": [],
    "projects": [],
    "achievements": [],
}


class ResumeJobHelpersTests(APITestCase):
    def test_flatten_skills_splits_grouped_entries(self):
        self.assertEqual(
            flatten_skills(PARSED["skills"]),
            ["Python", "SQL", "React.js", "Natural Language Processing (NLP, OCR)"],
        )

    def test_search_terms_use_clean_titles_then_skills(self):
        terms = build_search_terms(PARSED)
        self.assertEqual(terms[0], "Backend Developer")
        self.assertIn("Python", terms)

    def test_strip_html(self):
        self.assertEqual(strip_html("<p>Hello&nbsp;<b>world</b></p>"), "Hello world")


class ResumeJobsEndpointTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("asha", "asha@example.com", "pass12345!")
        self.client.force_authenticate(self.user)
        candidate, _ = Candidate.objects.get_or_create(user=self.user)
        self.resume = Resume.objects.create(
            candidate=candidate,
            original_filename="resume.pdf",
            extracted_text="x" * 100,
            text_extracted=True,
            parsed_data=PARSED,
            parse_status=Resume.ParseStatus.PARSED,
        )

    def test_requires_parsed_resume(self):
        self.resume.parse_status = Resume.ParseStatus.NOT_STARTED
        self.resume.save()
        response = self.client.post(f"/api/resumes/{self.resume.id}/jobs/")
        self.assertEqual(response.status_code, 400)

    @patch("jobs.resume_jobs.search_jobs")
    def test_ranks_similar_listings(self, collect):
        collect.return_value = (
            [
                Listing("Python Django Developer", "Good Co", "Build Django REST APIs in Python with SQL.", "Remote", "https://example.com/1", "Test"),
                Listing("Pastry Chef", "Bakery", "Bake bread and croissants daily.", "Paris", "https://example.com/2", "Test"),
            ],
            [],
        )
        response = self.client.post(f"/api/resumes/{self.resume.id}/jobs/")
        self.assertEqual(response.status_code, 200, response.data)
        titles = [match["job_title"] for match in response.data["matches"]]
        self.assertEqual(titles[0], "Python Django Developer")
        self.assertIn("Python", response.data["matches"][0]["matched_skills"])
        self.assertEqual(JobMatch.objects.filter(candidate__user=self.user).count(), 2)

    @patch("jobs.resume_jobs.search_jobs")
    def test_last_search_is_saved_and_returned_later(self, search):
        search.return_value = (
            [Listing("Python Django Developer", "Good Co", "Django APIs in Python.", "Remote", "https://example.com/saved", "Test")],
            [],
        )
        self.assertEqual(self.client.get(f"/api/resumes/{self.resume.id}/jobs/").status_code, 204)
        posted = self.client.post(f"/api/resumes/{self.resume.id}/jobs/", {"posted_within": "7"}, format="json")
        self.assertEqual(posted.status_code, 200)

        later = self.client.get(f"/api/resumes/{self.resume.id}/jobs/")
        self.assertEqual(later.status_code, 200)
        self.assertEqual([m["job_title"] for m in later.data["matches"]], ["Python Django Developer"])
        self.assertEqual(later.data["filters"]["posted_within"], "7")
        self.assertTrue(later.data["searched_at"])
        self.assertEqual(search.call_count, 1)  # coming back does not search again

        other = get_user_model().objects.create_user("other", "other@example.com", "pass12345!")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/resumes/{self.resume.id}/jobs/").status_code, 404)


class SkillNamesTests(APITestCase):
    def test_skills_are_named_properly_and_not_duplicated(self):
        from jobs.resume_jobs import listing_skills

        listing = Listing("Dev", "X", "Python, FastAPI, AWS and CI/CD. Build REST APIs with React and React.js.", "Remote", "u", "T")
        skills = listing_skills(listing, ["Python", "REST APIs", "React.js"])
        self.assertEqual(skills, ["AWS", "CI/CD", "FastAPI", "Python", "React.js", "REST APIs"])
