"""Live job search across public job APIs.

Every search is dynamic: providers are queried with the user's keywords and location.

Keyless providers (always on, remote roles): Himalayas, Jobicy, RemoteOK, Remotive.
Key-based aggregators (on when their key is set in .env) cover on-site/hybrid roles and
postings that originate on LinkedIn, Indeed, Glassdoor, Naukri and company sites:
  - JSearch (RapidAPI, Google for Jobs data)   JSEARCH_API_KEY
  - Adzuna                                     ADZUNA_APP_ID + ADZUNA_APP_KEY
  - Jooble                                     JOOBLE_API_KEY

LinkedIn, Indeed and Naukri offer no public job-search API and forbid scraping, so the app
also returns prefilled search links to those portals instead of scraping them.
"""

import hashlib
import html
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable

from django.conf import settings
from django.core.cache import cache
from django.utils.dateparse import parse_datetime

logger = logging.getLogger(__name__)

USER_AGENT = "JobAgent/1.0 (local job assistant)"
SEARCH_CACHE_SECONDS = 60 * 60
FEED_CACHE_SECONDS = 6 * 60 * 60

REMOTE_ANYWHERE = ("worldwide", "anywhere", "global", "remote")
QUERY_STOPWORDS = frozenset("a an and the of for in at to with job jobs role roles remote".split())


@dataclass
class Listing:
    title: str
    company: str
    description: str
    location: str
    url: str
    provider: str
    remote: bool = True
    tags: list[str] = field(default_factory=list)
    posted_at: datetime | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    publisher: str = ""  # original portal, e.g. "LinkedIn" for JSearch results

    def __post_init__(self):
        # Feeds mix naive and aware timestamps; store everything as UTC so dates compare and save cleanly.
        if self.posted_at is not None and self.posted_at.tzinfo is None:
            self.posted_at = self.posted_at.replace(tzinfo=timezone.utc)
        self.url = strip_tracking(self.url)


def strip_tracking(url: str) -> str:
    """Drop utm_* parameters; Adzuna puts our App ID in utm_source, which must not reach browsers."""
    if not url or "utm_" not in url:
        return url
    parts = urllib.parse.urlsplit(url)
    query = [(key, value) for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if not key.lower().startswith("utm_")]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


def _fix_mojibake(text: str) -> str:
    if "â€" in text or "Ã" in text:
        try:
            return text.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return text
    return text


def strip_html(value: str) -> str:
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", value or "", flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = _fix_mojibake(html.unescape(text))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    return text.strip()


def _decimal(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value))
    except Exception:
        return None
    return number if number > 0 else None


def _timestamp(value: Any) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError, OSError):
        return None


def _request_json(url: str, *, headers: dict | None = None, body: dict | None = None, ttl: int = SEARCH_CACHE_SECONDS) -> Any:
    raw_key = url + (json.dumps(body, sort_keys=True) if body else "")
    cache_key = "jobsearch:" + hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", "Content-Type": "application/json", **(headers or {})},
        method="POST" if body is not None else "GET",
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))
    cache.set(cache_key, payload, ttl)
    return payload


def query_tokens(query: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9+#.]+", query.lower()) if token not in QUERY_STOPWORDS]


def matches_query(listing: Listing, query: str) -> bool:
    """Local keyword filter for feeds that cannot search server-side."""
    tokens = query_tokens(query)
    if not tokens:
        return True
    title = f"{listing.title} {' '.join(listing.tags)}".lower()
    hits = sum(1 for token in tokens if token in title)
    return hits >= max(1, (len(tokens) + 1) // 2)


# Role words: the kind of job. Variants within a group count as the same role.
ROLE_GROUPS = [
    {"developer", "engineer", "programmer", "sde", "development"},
    {"analyst", "analytics"},
    {"manager", "management", "head"},
    {"designer", "design"},
    {"consultant", "advisor", "adviser"},
    {"scientist", "science"},
    {"architect"},
    {"accountant", "accounting", "accounts"},
    {"administrator", "admin"},
    {"executive", "officer", "specialist", "associate", "coordinator"},
    {"intern", "internship", "trainee"},
    {"recruiter", "recruitment", "talent"},
    {"writer", "editor"},
    {"tester", "qa", "sdet"},
]
ROLE_WORDS = {word: index for index, group in enumerate(ROLE_GROUPS) for word in group}
# Seniority words never decide whether a job is relevant.
SENIORITY_WORDS = frozenset("senior sr junior jr lead principal staff entry level mid i ii iii iv".split())


def _stem(word: str) -> str:
    # Crude stemming so finance/financial, strategic/strategy and develop/developer match.
    return word[:5] if len(word) > 5 else word


def _title_words(title: str) -> set[str]:
    return {_stem(word) for word in re.findall(r"[a-z0-9+#.]+", title.lower())}


def query_parts(query: str) -> tuple[list[str], list[int]]:
    """Split a search into subject words (python, finance) and role groups (developer, analyst)."""
    subjects, roles = [], []
    for token in query_tokens(query):
        if token in ROLE_WORDS:
            roles.append(ROLE_WORDS[token])
        elif token not in SENIORITY_WORDS:
            subjects.append(token)
    return subjects, roles


def title_relevance(title: str, query: str) -> int:
    """2 = subject and role both match, 1 = subject matches only, 0 = unrelated."""
    subjects, roles = query_parts(query)
    words = _title_words(title)
    subject_hit = not subjects or any(_stem(subject) in words for subject in subjects)
    role_hit = not roles or any(
        any(_stem(variant) in words for variant in ROLE_GROUPS[role]) for role in roles
    )
    if not subjects:  # e.g. "Developer": the role is the subject
        return 2 if role_hit else 0
    if subject_hit and role_hit:
        return 2
    return 1 if subject_hit else 0


def filter_relevant(listings: list[Listing], query: str, minimum: int = 5) -> list[Listing]:
    """Keep listings whose title fits the search; fall back to subject-only matches when too few."""
    exact = [item for item in listings if title_relevance(item.title, query) == 2]
    if len(exact) >= minimum:
        return exact
    return exact + [item for item in listings if title_relevance(item.title, query) == 1]


# --- Keyless providers (remote roles) ---------------------------------------------------


def search_himalayas(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    params = urllib.parse.urlencode({"q": query, "limit": 50})
    payload = _request_json(f"https://himalayas.app/jobs/api/search?{params}")
    listings = []
    for item in payload.get("jobs") or []:
        restrictions = item.get("locationRestrictions") or []
        listings.append(
            Listing(
                title=item.get("title") or "",
                company=item.get("companyName") or "",
                description=strip_html(item.get("description") or item.get("excerpt") or ""),
                location=", ".join(restrictions) or "Remote (worldwide)",
                url=item.get("applicationLink") or item.get("guid") or "",
                provider="Himalayas",
                tags=list(item.get("categories") or []),
                posted_at=_timestamp(item.get("pubDate")),
                salary_min=_decimal(item.get("minSalary")),
                salary_max=_decimal(item.get("maxSalary")),
            )
        )
    return listings


def search_jobicy(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    params = urllib.parse.urlencode({"count": 50, "tag": query})
    payload = _request_json(f"https://jobicy.com/api/v2/remote-jobs?{params}")
    listings = []
    for item in payload.get("jobs") or []:
        listings.append(
            Listing(
                title=_fix_mojibake(html.unescape(item.get("jobTitle") or "")),
                company=_fix_mojibake(html.unescape(item.get("companyName") or "")),
                description=strip_html(item.get("jobDescription") or item.get("jobExcerpt") or ""),
                location=item.get("jobGeo") or "Remote",
                url=item.get("url") or "",
                provider="Jobicy",
                tags=list(item.get("jobIndustry") or []),
                posted_at=parse_datetime(item.get("pubDate") or ""),
                salary_min=_decimal(item.get("salaryMin")),
                salary_max=_decimal(item.get("salaryMax")),
            )
        )
    return listings


def search_remoteok(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    payload = _request_json("https://remoteok.com/api", ttl=FEED_CACHE_SECONDS)
    listings = []
    for item in payload if isinstance(payload, list) else []:
        if not item.get("position"):
            continue  # first element is the legal notice
        listings.append(
            Listing(
                title=strip_html(item.get("position") or ""),
                company=strip_html(item.get("company") or ""),
                description=strip_html(item.get("description") or ""),
                location=item.get("location") or "Remote",
                url=item.get("url") or item.get("apply_url") or "",
                provider="RemoteOK",
                tags=[str(tag) for tag in item.get("tags") or []],
                posted_at=parse_datetime(item.get("date") or ""),
                salary_min=_decimal(item.get("salary_min")),
                salary_max=_decimal(item.get("salary_max")),
            )
        )
    return [listing for listing in listings if matches_query(listing, query)]


def search_remotive(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    payload = _request_json("https://remotive.com/api/remote-jobs", ttl=FEED_CACHE_SECONDS)
    listings = []
    for item in payload.get("jobs") or []:
        published = item.get("publication_date") or ""
        listings.append(
            Listing(
                title=item.get("title") or "",
                company=item.get("company_name") or "",
                description=strip_html(item.get("description") or ""),
                location=item.get("candidate_required_location") or "Remote",
                url=item.get("url") or "",
                provider="Remotive",
                tags=list(item.get("tags") or []),
                posted_at=parse_datetime(published + "+00:00") if published else None,
            )
        )
    return [listing for listing in listings if matches_query(listing, query)]


# --- Key-based aggregators (LinkedIn/Indeed/Glassdoor/Naukri postings, on-site roles) --------


def _jsearch_date_posted(max_age_days: int | None) -> str:
    if max_age_days is None:
        return "all"
    for limit, label in ((1, "today"), (3, "3days"), (7, "week"), (31, "month")):
        if max_age_days <= limit:
            return label
    return "all"


def search_jsearch(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    text = f"{query} in {location}" if location else query
    # One page per request keeps the free plan's monthly quota for more searches.
    params = {
        "query": text,
        "page": 1,
        "num_pages": 1,
        "country": _adzuna_country(location),
        "date_posted": _jsearch_date_posted(max_age_days),
    }
    if remote_only:
        params["work_from_home"] = "true"
    payload = _request_json(
        "https://jsearch.p.rapidapi.com/search-v2?" + urllib.parse.urlencode(params),
        headers={"X-RapidAPI-Key": settings.JSEARCH_API_KEY, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
    )
    data = payload.get("data") or []
    jobs = data.get("jobs") or [] if isinstance(data, dict) else data  # search-v2 nests jobs under data
    listings = []
    for item in jobs:
        place = item.get("job_location") or ", ".join(
            part for part in (item.get("job_city"), item.get("job_state"), item.get("job_country")) if part
        )
        listings.append(
            Listing(
                title=item.get("job_title") or "",
                company=item.get("employer_name") or "",
                description=strip_html(item.get("job_description") or ""),
                location=place or ("Remote" if item.get("job_is_remote") else ""),
                url=item.get("job_apply_link") or item.get("job_google_link") or "",
                provider="JSearch",
                publisher=item.get("job_publisher") or "",
                remote=bool(item.get("job_is_remote")),
                posted_at=parse_datetime(item.get("job_posted_at_datetime_utc") or ""),
                salary_min=_decimal(item.get("job_min_salary")),
                salary_max=_decimal(item.get("job_max_salary")),
            )
        )
    return listings


def _adzuna_country(location: str) -> str:
    countries = {"india": "in", "united kingdom": "gb", "uk": "gb", "usa": "us", "united states": "us",
                 "canada": "ca", "australia": "au", "germany": "de", "singapore": "sg", "france": "fr"}
    lowered = location.lower()
    for name, code in countries.items():
        if re.search(rf"\b{re.escape(name)}\b", lowered):
            return code
    return settings.ADZUNA_COUNTRY


def search_adzuna(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    country = _adzuna_country(location)
    city = location.split(",")[0].strip()
    if city.lower() in ("india", "uk", "usa", "united states", "united kingdom"):
        city = ""
    params = {
        "app_id": settings.ADZUNA_APP_ID,
        "app_key": settings.ADZUNA_APP_KEY,
        "results_per_page": 50,
        "what": f"{query} remote" if remote_only else query,
        "content-type": "application/json",
    }
    if max_age_days:
        params["max_days_old"] = max_age_days
    if city:
        params["where"] = city
    base = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1?"
    results = _request_json(base + urllib.parse.urlencode(params)).get("results") or []
    if len(results) < 10 and len(query_tokens(query)) > 1:
        # Broaden carefully: keep the role word required, accept any one subject word.
        subjects, roles = query_parts(query)
        role_words = [token for token in query_tokens(query) if token in ROLE_WORDS]
        broader = {key: value for key, value in params.items() if key != "what"}
        if role_words:
            broader["what"] = " ".join(role_words)
        broader["what_or"] = " ".join(subjects or query_tokens(query))
        seen = {item.get("redirect_url") for item in results}
        results += [
            item for item in _request_json(base + urllib.parse.urlencode(broader)).get("results") or []
            if item.get("redirect_url") not in seen
        ]
    listings = []
    for item in results:
        description = strip_html(item.get("description") or "")
        listings.append(
            Listing(
                title=strip_html(item.get("title") or ""),
                company=(item.get("company") or {}).get("display_name") or "",
                description=description,
                location=(item.get("location") or {}).get("display_name") or location,
                url=item.get("redirect_url") or "",
                provider="Adzuna",
                remote="remote" in f"{item.get('title', '')} {description}".lower(),
                tags=[],  # Adzuna categories ("IT Jobs") are not skills
                posted_at=parse_datetime(item.get("created") or ""),
                salary_min=_decimal(item.get("salary_min")),
                salary_max=_decimal(item.get("salary_max")),
            )
        )
    return listings


def search_jooble(query: str, location: str, remote_only: bool, max_age_days: int | None = None) -> list[Listing]:
    body = {"keywords": f"{query} remote" if remote_only else query, "location": location or ""}
    if max_age_days:
        body["datecreatedfrom"] = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).strftime("%Y-%m-%d")
    payload = _request_json(f"https://jooble.org/api/{settings.JOOBLE_API_KEY}", body=body)
    listings = []
    for item in payload.get("jobs") or []:
        description = strip_html(item.get("snippet") or "")
        listings.append(
            Listing(
                title=strip_html(item.get("title") or ""),
                company=item.get("company") or "",
                description=description,
                location=item.get("location") or location,
                url=item.get("link") or "",
                provider="Jooble",
                publisher=item.get("source") or "",
                remote="remote" in f"{item.get('title', '')} {item.get('location', '')}".lower(),
                posted_at=parse_datetime(item.get("updated") or ""),
            )
        )
    return listings


@dataclass(frozen=True)
class Provider:
    name: str
    search: Callable[..., list[Listing]]
    covers: str
    remote_only: bool = True
    setting_names: tuple[str, ...] = ()

    @property
    def enabled(self) -> bool:
        return all(getattr(settings, name, "") for name in self.setting_names)


PROVIDERS = [
    Provider("JSearch", search_jsearch, "LinkedIn, Indeed, Glassdoor, ZipRecruiter and company sites", False, ("JSEARCH_API_KEY",)),
    Provider("Adzuna", search_adzuna, "Job boards in India, UK, US and more", False, ("ADZUNA_APP_ID", "ADZUNA_APP_KEY")),
    Provider("Jooble", search_jooble, "Naukri, Indeed, Monster and 70+ boards", False, ("JOOBLE_API_KEY",)),
    Provider("Himalayas", search_himalayas, "Remote jobs"),
    Provider("Jobicy", search_jobicy, "Remote jobs"),
    Provider("RemoteOK", search_remoteok, "Remote jobs"),
    Provider("Remotive", search_remotive, "Remote jobs"),
]


def provider_status() -> list[dict[str, Any]]:
    return [
        {
            "name": provider.name,
            "covers": provider.covers,
            "enabled": provider.enabled,
            "remote_only": provider.remote_only,
        }
        for provider in PROVIDERS
    ]


def location_matches(listing: Listing, location: str) -> bool:
    if not location:
        return True
    wanted = {part.strip().lower() for part in re.split(r"[,/]", location) if part.strip()}
    place = listing.location.lower()
    if any(part in place for part in wanted):
        return True
    # Remote roles open worldwide suit any location.
    return listing.remote and (not place or any(word in place for word in REMOTE_ANYWHERE) and "only" not in place)


COMPANY_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|limited|pvt|private|corp|corporation|co|company|plc|gmbh|llp|"
    r"technologies|technology|solutions|services|pharmaceuticals|india|global|group)\b"
)


def _company_key(company: str) -> str:
    """'Regeneron Pharmaceuticals, Inc.' and 'Regeneron' are the same employer."""
    words = COMPANY_SUFFIXES.sub(" ", re.sub(r"[^a-z0-9 ]", " ", company.lower())).split()
    return " ".join(words[:2])


def is_recent(listing: Listing, max_age_days: int | None) -> bool:
    if not max_age_days:
        return True
    if listing.posted_at is None:
        return False  # undated listings can't be shown as recent
    return listing.posted_at >= datetime.now(timezone.utc) - timedelta(days=max_age_days)


def search_jobs(
    queries: list[str], location: str = "", remote_only: bool = False, max_age_days: int | None = None
) -> tuple[list[Listing], list[str]]:
    """Query every enabled provider for each query in parallel; return unique listings and warnings."""
    tasks = [
        (provider, query)
        for provider in PROVIDERS
        if provider.enabled
        for query in queries
        if query.strip()
    ]
    warnings: list[str] = []
    listings: list[Listing] = []

    def run(task):
        provider, query = task
        try:
            return provider.search(query, location, remote_only, max_age_days), None
        except urllib.error.HTTPError as exc:
            logger.warning("Job provider %s failed for %r: HTTP %s", provider.name, query, exc.code)
            # Bad keys and used-up quotas are an admin problem; the log says which.
            return [], f"{provider.name} is unavailable right now."
        except Exception as exc:  # one source failing should not block the rest
            logger.warning("Job provider %s failed for %r: %s", provider.name, query, type(exc).__name__)
            return [], f"{provider.name} is unavailable right now."

    with ThreadPoolExecutor(max_workers=8) as pool:
        for found, warning in pool.map(run, tasks):
            listings.extend(found)
            if warning and warning not in warnings:
                warnings.append(warning)

    unique: dict[str, Listing] = {}
    seen_titles: set[tuple[str, str]] = set()
    for listing in listings:
        key = (re.sub(r"\W+", " ", listing.title.lower()).strip(), _company_key(listing.company))
        if not listing.url or not listing.title or listing.url in unique or key in seen_titles:
            continue
        if remote_only and not listing.remote:
            continue
        if not is_recent(listing, max_age_days):
            continue
        unique[listing.url] = listing
        seen_titles.add(key)
    results = list(unique.values())

    # Prefer roles open to the requested location; keep the rest only if too few match.
    local = [item for item in results if location_matches(item, location)]
    if len(local) >= 10 or (location and local):
        results = local + ([] if len(local) >= 10 else [item for item in results if item not in local])
    return results, warnings


def portal_links(
    query: str, location: str = "", remote_only: bool = False, max_age_days: int | None = None
) -> list[dict[str, str]]:
    """Prefilled searches on portals that have no public API (opened by the user, not scraped)."""
    q = urllib.parse.quote_plus(query)
    loc = urllib.parse.quote_plus(location)
    slug = lambda value: re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    india = "india" in location.lower() or any(
        city in location.lower() for city in ("hyderabad", "bengaluru", "bangalore", "chennai", "pune", "mumbai", "delhi", "noida", "gurgaon", "gurugram", "kolkata")
    )
    city = slug(location.split(",")[0]) if location else ""
    naukri = f"https://www.naukri.com/{slug(query)}-jobs" + (f"-in-{city}" if city else "")
    if max_age_days:
        naukri += f"?jobAge={max_age_days}"
    linkedin_age = f"&f_TPR=r{max_age_days * 86400}" if max_age_days else ""
    indeed_age = f"&fromage={max_age_days}" if max_age_days else ""
    glassdoor_age = f"&fromAge={max_age_days}" if max_age_days else ""
    links = [
        {"name": "LinkedIn", "url": f"https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}" + ("&f_WT=2" if remote_only else "") + linkedin_age},
        {"name": "Indeed", "url": f"https://{'in' if india else 'www'}.indeed.com/jobs?q={q}&l={'remote' if remote_only else loc}{indeed_age}"},
        {"name": "Glassdoor", "url": f"https://www.glassdoor.{'co.in' if india else 'com'}/Job/jobs.htm?sc.keyword={q}&locKeyword={loc}{glassdoor_age}"},
        {"name": "Google Jobs", "url": f"https://www.google.com/search?ibp=htl;jobs&q={urllib.parse.quote_plus(f'{query} jobs {location}'.strip())}"},
    ]
    if india or not location:
        links.insert(1, {"name": "Naukri", "url": naukri})
    return links
