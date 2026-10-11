from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APITestCase

from jobs import providers
from jobs.providers import Listing, location_matches, portal_links, search_jobs


class ProviderParsingTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @override_settings(JSEARCH_API_KEY="test-key")
    @patch("jobs.providers._request_json")
    def test_jsearch_keeps_original_publisher(self, request_json):
        request_json.return_value = {"data": {"cursor": "x", "jobs": [{
            "job_title": "Strategic Finance Analyst",
            "employer_name": "Acme",
            "job_publisher": "LinkedIn",
            "job_description": "<p>FP&amp;A and forecasting</p>",
            "job_apply_link": "https://www.linkedin.com/jobs/view/1",
            "job_city": "Hyderabad",
            "job_country": "IN",
            "job_is_remote": False,
        }]}}
        [listing] = providers.search_jsearch("Strategic Finance Analyst", "Hyderabad, India", False)
        self.assertEqual(listing.publisher, "LinkedIn")
        self.assertEqual(listing.location, "Hyderabad, IN")
        self.assertEqual(listing.description, "FP&A and forecasting")
        url = request_json.call_args.args[0]
        self.assertIn("/search-v2?", url)
        self.assertIn("query=Strategic+Finance+Analyst+in+Hyderabad", url)
        self.assertIn("country=in", url)

    @override_settings(ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key", ADZUNA_COUNTRY="gb")
    @patch("jobs.providers._request_json")
    def test_adzuna_picks_country_from_location(self, request_json):
        request_json.return_value = {"results": [{
            "title": "Finance Analyst", "company": {"display_name": "Beta"}, "description": "Budgeting",
            "location": {"display_name": "Hyderabad"}, "redirect_url": "https://adzuna.example/1",
        }]}
        [listing] = providers.search_adzuna("Finance Analyst", "Hyderabad, India", False)
        url = request_json.call_args.args[0]
        self.assertIn("/jobs/in/search/1", url)
        self.assertIn("where=Hyderabad", url)
        self.assertEqual(listing.company, "Beta")

    @override_settings(JOOBLE_API_KEY="k")
    @patch("jobs.providers._request_json")
    def test_jooble_posts_keywords_and_location(self, request_json):
        request_json.return_value = {"jobs": [{"title": "Analyst", "company": "C", "link": "https://j.example/1", "source": "naukri.com", "location": "Hyderabad"}]}
        [listing] = providers.search_jooble("Analyst", "Hyderabad", False)
        self.assertEqual(request_json.call_args.kwargs["body"], {"keywords": "Analyst", "location": "Hyderabad"})
        self.assertEqual(listing.publisher, "naukri.com")

    @override_settings(JSEARCH_API_KEY="", ADZUNA_APP_ID="", ADZUNA_APP_KEY="", JOOBLE_API_KEY="")
    def test_keyed_providers_disabled_without_keys(self):
        enabled = {provider.name for provider in providers.PROVIDERS if provider.enabled}
        self.assertNotIn("JSearch", enabled)
        self.assertIn("Himalayas", enabled)

    def test_location_matching(self):
        local = Listing("A", "B", "", "Hyderabad, Telangana", "u1", "T", remote=False)
        us_only = Listing("A", "B", "", "United States", "u2", "T", remote=True)
        worldwide = Listing("A", "B", "", "Worldwide", "u3", "T", remote=True)
        self.assertTrue(location_matches(local, "Hyderabad, India"))
        self.assertFalse(location_matches(us_only, "Hyderabad, India"))
        self.assertTrue(location_matches(worldwide, "Hyderabad, India"))

    def test_portal_links_are_prefilled(self):
        links = {link["name"]: link["url"] for link in portal_links("Strategic Finance Analyst", "Hyderabad, India")}
        self.assertIn("keywords=Strategic+Finance+Analyst", links["LinkedIn"])
        self.assertEqual(links["Naukri"], "https://www.naukri.com/strategic-finance-analyst-jobs-in-hyderabad")
        self.assertTrue(links["Indeed"].startswith("https://in.indeed.com/"))

    def test_search_jobs_dedupes_and_survives_failing_provider(self):
        def ok(query, location, remote_only, max_age_days=None):
            return [
                Listing("Analyst", "Acme", "", "Worldwide", "https://a/1", "One"),
                Listing("Analyst", "Acme", "", "Worldwide", "https://b/1", "Two"),
            ]

        def broken(query, location, remote_only, max_age_days=None):
            raise OSError("down")

        fake = [providers.Provider("One", ok, "x"), providers.Provider("Broken", broken, "x")]
        with patch.object(providers, "PROVIDERS", fake):
            listings, warnings = search_jobs(["analyst"], "Hyderabad")
        self.assertEqual(len(listings), 1)
        self.assertEqual(warnings, ["Broken is unavailable right now."])


class JobSearchEndpointTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("seeker", "seeker@example.com", "pass12345!")
        self.client.force_authenticate(self.user)

    def test_get_returns_sources(self):
        response = self.client.get("/api/jobs/search/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(source["name"] == "JSearch" for source in response.data["sources"]))

    @patch("jobs.resume_jobs.search_jobs")
    def test_post_ranks_title_matches_first(self, search):
        search.return_value = (
            [
                Listing("Pastry Chef", "Bakery", "Bake bread.", "Hyderabad", "https://x/2", "Test", remote=False),
                Listing("Strategic Finance Analyst", "Acme", "Forecasting, budgeting and Excel models.", "Hyderabad", "https://x/1", "JSearch", publisher="LinkedIn", remote=False),
            ],
            [],
        )
        response = self.client.post("/api/jobs/search/", {"query": "Strategic Finance Analyst", "location": "Hyderabad"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        first = response.data["matches"][0]
        self.assertEqual(first["job_title"], "Strategic Finance Analyst")
        self.assertEqual(first["job_publisher"], "LinkedIn")
        self.assertTrue(any(link["name"] == "LinkedIn" for link in response.data["portal_links"]))


class DateFilterTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_search_jobs_drops_old_and_undated_listings(self):
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)

        def feed(query, location, remote_only, max_age_days=None):
            return [
                Listing("Fresh", "A", "", "Worldwide", "https://x/1", "T", posted_at=now - timedelta(hours=5)),
                Listing("Week old", "B", "", "Worldwide", "https://x/2", "T", posted_at=now - timedelta(days=6)),
                Listing("Ancient", "C", "", "Worldwide", "https://x/3", "T", posted_at=now - timedelta(days=1500)),
                Listing("Undated", "D", "", "Worldwide", "https://x/4", "T"),
            ]

        with patch.object(providers, "PROVIDERS", [providers.Provider("T", feed, "x")]):
            day, _ = search_jobs(["a"], max_age_days=1)
            week, _ = search_jobs(["a"], max_age_days=7)
            anytime, _ = search_jobs(["a"], max_age_days=None)
        self.assertEqual([item.title for item in day], ["Fresh"])
        self.assertEqual([item.title for item in week], ["Fresh", "Week old"])
        self.assertEqual(len(anytime), 4)

    @override_settings(ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key")
    @patch("jobs.providers._request_json", return_value={"results": []})
    def test_adzuna_sends_max_days_old(self, request_json):
        providers.search_adzuna("Analyst", "Hyderabad", False, max_age_days=7)
        self.assertIn("max_days_old=7", request_json.call_args_list[0].args[0])

    def test_jsearch_date_mapping(self):
        self.assertEqual(providers._jsearch_date_posted(1), "today")
        self.assertEqual(providers._jsearch_date_posted(7), "week")
        self.assertEqual(providers._jsearch_date_posted(None), "all")


class SortByDateEndpointTests(APITestCase):
    @patch("jobs.resume_jobs.search_jobs")
    def test_sort_by_date_and_invalid_filter(self, search):
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        user = get_user_model().objects.create_user("dated", "dated@example.com", "pass12345!")
        self.client.force_authenticate(user)
        search.return_value = (
            [
                Listing("Finance Analyst", "Old Co", "Finance analyst role", "Hyderabad", "https://d/1", "T", remote=False, posted_at=(now - timedelta(days=20)).replace(tzinfo=None)),  # naive, like Jooble
                Listing("Finance Analyst", "New Co", "Finance analyst role", "Hyderabad", "https://d/2", "T", remote=False, posted_at=now - timedelta(hours=2)),
            ],
            [],
        )
        response = self.client.post("/api/jobs/search/", {"query": "Finance Analyst", "posted_within": "30", "sort": "date"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["matches"][0]["company"], "New Co")
        self.assertEqual(search.call_args.args[3], 30)

        bad = self.client.post("/api/jobs/search/", {"query": "x", "posted_within": "5"}, format="json")
        self.assertEqual(bad.status_code, 400)


class TitleRelevanceTests(SimpleTestCase):
    def test_subject_and_role_must_match(self):
        from jobs.providers import title_relevance

        query = "Strategic Finance Analyst"
        self.assertEqual(title_relevance("Senior Financial Analyst, FP&A", query), 2)
        self.assertEqual(title_relevance("Senior Analyst, Strategic Finance", query), 2)
        self.assertEqual(title_relevance("Procurement Analyst", query), 0)
        self.assertEqual(title_relevance("Cloud Finance Functional Consultant", query), 1)
        self.assertEqual(title_relevance("Product Development Engineer II - Python", "Python Developer"), 2)
        self.assertEqual(title_relevance("Snowflake Data Engineer", "Python Developer"), 0)
        self.assertEqual(title_relevance("Backend Engineer", "Developer"), 2)

    def test_filter_relevant_prefers_exact_matches(self):
        from jobs.providers import filter_relevant

        def listing(title):
            return Listing(title, "C", "", "Hyderabad", f"https://t/{title}", "T")

        many = [listing(f"Finance Analyst {n}") for n in range(5)] + [listing("Finance Consultant"), listing("Sales Analyst")]
        self.assertEqual(len(filter_relevant(many, "Finance Analyst")), 5)
        few = [listing("Finance Analyst"), listing("Finance Consultant"), listing("Sales Analyst")]
        self.assertEqual([item.title for item in filter_relevant(few, "Finance Analyst")], ["Finance Analyst", "Finance Consultant"])


class DedupeTests(SimpleTestCase):
    def test_same_job_from_two_sources_is_shown_once(self):
        def feed(query, location, remote_only, max_age_days=None):
            return [
                Listing("Senior Analyst, Strategic Finance", "Regeneron Pharmaceuticals, Inc.", "", "Hyderabad", "https://a/1", "A"),
                Listing("Senior Analyst - Strategic Finance", "Regeneron", "", "Hyderabad", "https://b/1", "B"),
                Listing("Senior Analyst, Strategic Finance", "Amazon", "", "Hyderabad", "https://c/1", "C"),
            ]

        with patch.object(providers, "PROVIDERS", [providers.Provider("T", feed, "x")]):
            listings, _ = search_jobs(["finance"])
        self.assertEqual([item.company for item in listings], ["Regeneron Pharmaceuticals, Inc.", "Amazon"])


class TrackingStripTests(SimpleTestCase):
    def test_app_id_is_removed_from_links(self):
        from jobs.providers import strip_tracking

        self.assertEqual(
            strip_tracking("https://www.adzuna.in/details/123?utm_medium=api&utm_source=SECRETID&se=abc"),
            "https://www.adzuna.in/details/123?se=abc",
        )
        self.assertEqual(strip_tracking("https://www.adzuna.in/details/123?utm_source=SECRETID"), "https://www.adzuna.in/details/123")
        self.assertEqual(strip_tracking("https://jobs.example/1?ref=x"), "https://jobs.example/1?ref=x")

    @override_settings(ADZUNA_APP_ID="SECRETID", ADZUNA_APP_KEY="key")
    @patch("jobs.providers._request_json")
    def test_adzuna_listings_never_carry_the_app_id(self, request_json):
        request_json.return_value = {"results": [{
            "title": "Analyst", "company": {"display_name": "C"}, "description": "d",
            "redirect_url": "https://www.adzuna.in/details/9?utm_medium=api&utm_source=SECRETID",
        }]}
        [listing] = providers.search_adzuna("Analyst", "Hyderabad", False)
        self.assertNotIn("SECRETID", listing.url)
