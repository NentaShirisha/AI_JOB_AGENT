"""Find live job listings that fit a candidate: from their resume, or from a keyword search.

Listings come from jobs.providers (live job APIs queried with the candidate's titles,
skills and location). Ranking runs locally: skill overlap plus text similarity
(Sentence Transformer, or TF-IDF when it cannot load). No paid LLM API is used.
"""

import logging
import re
from decimal import Decimal
from typing import Any

from django.db import transaction

from ai.resume_parser import flatten_skills
from candidates.models import Candidate, CandidateSkill
from matching.models import JobMatch
from matching.scoring import calculate_match, text_similarities

from .models import Job, JobPreference
from .providers import Listing, filter_relevant, portal_links, provider_status, search_jobs, strip_html  # noqa: F401

logger = logging.getLogger(__name__)

MAX_SEARCH_TERMS = 4
DEFAULT_RESULT_LIMIT = 20
DEFAULT_MAX_AGE_DAYS = 30
SORT_RELEVANCE = "relevance"
SORT_DATE = "date"

# Common skills looked for in listings that do not publish tags.
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "go", "golang", "rust", "c++", "c#", "ruby",
    "php", "kotlin", "swift", "scala", "sql", "nosql", "react", "react.js", "next.js", "vue",
    "angular", "svelte", "node.js", "express", "django", "flask", "fastapi", "spring", "rails",
    ".net", "html", "css", "tailwind", "graphql", "rest", "rest apis", "aws", "azure", "gcp",
    "docker", "kubernetes", "terraform", "ci/cd", "git", "linux", "postgresql", "mysql",
    "mongodb", "redis", "kafka", "spark", "pyspark", "airflow", "etl", "pandas", "numpy",
    "machine learning", "deep learning", "nlp", "computer vision", "llm", "generative ai",
    "tensorflow", "pytorch", "scikit-learn", "data analysis", "data engineering", "tableau",
    "power bi", "figma", "selenium", "playwright", "jest", "microservices", "devops",
    # Business, finance and general roles
    "excel", "financial modeling", "financial modelling", "fp&a", "budgeting", "forecasting",
    "accounting", "valuation", "variance analysis", "sap", "oracle", "netsuite", "quickbooks",
    "gaap", "ifrs", "audit", "taxation", "salesforce", "hubspot", "crm", "seo", "sem",
    "google analytics", "digital marketing", "content writing", "copywriting", "project management",
    "agile", "scrum", "jira", "stakeholder management", "communication", "negotiation",
    "customer service", "recruiting", "payroll", "supply chain", "procurement", "logistics",
    "autocad", "photoshop", "illustrator", "ui/ux", "product management", "business analysis",
]

TITLE_NOISE = re.compile(
    r"\b(intern(ship)?|trainee|part[- ]time|full[- ]time|contract|freelance|remote|"
    r"senior|sr\.?|junior|jr\.?|lead|associate|i{1,3}|iv)\b",
    flags=re.IGNORECASE,
)


class ResumeJobSearchError(Exception):
    pass


def resume_skills(parsed: dict[str, Any]) -> list[str]:
    skills = flatten_skills(parsed.get("skills") or [])
    for item in parsed.get("experience") or []:
        skills.extend(item.get("technologies") or [])
    for item in parsed.get("projects") or []:
        skills.extend(item.get("technologies") or [])
    return flatten_skills(skills)


def _clean_title(title: str) -> str:
    title = re.sub(r"\(.*?\)", " ", title or "")
    title = TITLE_NOISE.sub(" ", title)
    return re.sub(r"\s+", " ", title).strip(" ,-/")


def build_search_terms(parsed: dict[str, Any], preferred_roles: list[str] | None = None) -> list[str]:
    terms: list[str] = []
    for role in preferred_roles or []:
        terms.append(_clean_title(role))
    for item in parsed.get("experience") or []:
        terms.append(_clean_title(item.get("designation") or ""))
    skills = resume_skills(parsed)
    known = [skill for skill in skills if skill.lower() in COMMON_SKILLS]
    terms.extend((known or skills)[:3])

    unique: list[str] = []
    for term in terms:
        looks_like_phrase = " " in term or len(term) <= 25
        if term and looks_like_phrase and len(term) <= 60 and term.lower() not in {t.lower() for t in unique}:
            unique.append(term)
    return unique[:MAX_SEARCH_TERMS]


def resume_profile_text(parsed: dict[str, Any]) -> str:
    personal = parsed.get("personal_information") or {}
    parts = [parsed.get("summary") or ""]
    for item in parsed.get("experience") or []:
        description = " ".join(item.get("description") or [])
        parts.append(f"{item.get('designation') or ''} at {item.get('company') or ''}. {description}")
    for item in parsed.get("projects") or []:
        parts.append(f"{item.get('name') or ''}: {item.get('description') or ''}")
    parts.append("Skills: " + ", ".join(resume_skills(parsed)))
    if personal.get("location"):
        parts.append(f"Location: {personal['location']}")
    return " ".join(part for part in parts if part).strip()


def _latest_parsed_resume(candidate: Candidate) -> dict[str, Any] | None:
    resume = candidate.resumes.filter(parse_status="parsed").exclude(parsed_data=None).order_by("-version").first()
    return resume.parsed_data if resume else None


def candidate_profile_text(candidate: Candidate) -> str:
    parsed = _latest_parsed_resume(candidate)
    if parsed:
        return resume_profile_text(parsed)
    skills = ", ".join(skill.skill for skill in candidate.skills.all())
    experience = " ".join(
        f"{item.designation} at {item.company}. {item.description}" for item in candidate.experiences.all()
    )
    return f"{candidate.current_designation}. {experience} Skills: {skills}".strip(" .")


def candidate_location(candidate: Candidate, parsed: dict[str, Any] | None = None) -> str:
    personal = (parsed or {}).get("personal_information") or {}
    return (personal.get("location") or candidate.location or "").strip()


def _skill_pattern(skill: str) -> re.Pattern:
    return re.compile(r"(?<![\w+#.])" + re.escape(skill.lower()) + r"(?![\w+#])")


# How skills are written when shown to users (COMMON_SKILLS are lower-case for matching).
SKILL_DISPLAY = {
    "aws": "AWS", "gcp": "GCP", "sql": "SQL", "nosql": "NoSQL", "html": "HTML", "css": "CSS", "php": "PHP",
    "c++": "C++", "c#": "C#", ".net": ".NET", "ci/cd": "CI/CD", "etl": "ETL", "nlp": "NLP", "llm": "LLM",
    "ui/ux": "UI/UX", "qa": "QA", "crm": "CRM", "seo": "SEO", "sem": "SEM", "gaap": "GAAP", "ifrs": "IFRS",
    "fp&a": "FP&A", "sap": "SAP", "javascript": "JavaScript", "typescript": "TypeScript", "react.js": "React.js",
    "next.js": "Next.js", "node.js": "Node.js", "fastapi": "FastAPI", "graphql": "GraphQL", "postgresql": "PostgreSQL",
    "mysql": "MySQL", "mongodb": "MongoDB", "pyspark": "PySpark", "pytorch": "PyTorch", "tensorflow": "TensorFlow",
    "scikit-learn": "scikit-learn", "numpy": "NumPy", "power bi": "Power BI", "netsuite": "NetSuite",
    "quickbooks": "QuickBooks", "hubspot": "HubSpot", "autocad": "AutoCAD", "jira": "Jira", "rest apis": "REST APIs",
    "rest": "REST", "golang": "Go", "go": "Go", "devops": "DevOps", "github": "GitHub",
}


def display_skill(skill: str) -> str:
    key = skill.strip().lower()
    if key in SKILL_DISPLAY:
        return SKILL_DISPLAY[key]
    return skill.strip() if any(ch.isupper() for ch in skill) else " ".join(word.capitalize() for word in key.split())


def listing_skills(listing: Listing, candidate_skills: list[str]) -> list[str]:
    """Skills a listing asks for, written properly (e.g. AWS, FastAPI), one entry per skill."""
    text = f"{listing.title}\n{listing.description}\n{' '.join(listing.tags)}".lower()
    found: dict[str, str] = {}
    for tag in listing.tags:
        if tag and len(tag) <= 40:
            found.setdefault(tag.strip().lower(), display_skill(tag))
    for skill in [*candidate_skills, *COMMON_SKILLS]:
        if len(skill) <= 40 and _skill_pattern(skill).search(text):
            found.setdefault(skill.lower(), display_skill(skill))
    # "rest" + "rest apis" or "react" + "react.js" are one skill: keep the more specific name.
    redundant = {key for key in found for other in found if other != key and other.startswith((key + " ", key + "."))}
    return sorted((name for key, name in found.items() if key not in redundant), key=str.lower)


def _sync_profile_skills(candidate: Candidate, skills: list[str]) -> None:
    # Matching reads profile skills; older parses stored grouped strings like "Languages: Python, Java".
    profile_skills = candidate.skills.all()
    if skills and (not profile_skills.exists() or profile_skills.filter(skill__contains=":").exists()):
        CandidateSkill.objects.filter(candidate=candidate).delete()
        CandidateSkill.objects.bulk_create(
            CandidateSkill(candidate=candidate, skill=skill[:128], category=CandidateSkill.Category.TECHNICAL)
            for skill in skills
        )


def rank_and_store(
    candidate: Candidate,
    listings: list[Listing],
    profile_text: str,
    skills: list[str],
    query: str = "",
    limit: int = DEFAULT_RESULT_LIMIT,
) -> list[JobMatch]:
    """Score listings against the candidate, persist the best as Job + JobMatch, return them in rank order."""
    preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
    excluded = {company.strip().lower() for company in preference.excluded_companies}
    listings = [item for item in listings if item.company.strip().lower() not in excluded]
    if not listings:
        return []

    job_texts = [f"{item.title}. {item.title}. {item.description[:3000]}" for item in listings]
    profile_similarity = text_similarities(profile_text, job_texts) if profile_text else [0.0] * len(listings)
    # For keyword searches, how well the title matches what was typed matters most.
    title_similarity = text_similarities(query, [item.title for item in listings]) if query else profile_similarity

    skill_set = {skill.lower() for skill in skills}
    scored = []
    for listing, similarity, title_score in zip(listings, profile_similarity, title_similarity):
        job_skills = listing_skills(listing, skills)
        overlap = len(skill_set & set(job_skills)) / max(len(job_skills), 1)
        if query:  # keyword search: the role typed matters most, then fit with the resume
            rank = title_score * 0.5 + similarity * 0.35 + overlap * 0.15
        else:
            rank = similarity * 0.5 + overlap * 0.2 + title_score * 0.3
        scored.append((rank, similarity, listing, job_skills))
    scored.sort(key=lambda item: item[0], reverse=True)

    matches = []
    with transaction.atomic():
        for _, similarity, listing, job_skills in scored[:limit]:
            job, _ = Job.objects.update_or_create(
                url=listing.url[:1000],
                defaults={
                    "title": listing.title[:255],
                    "company": (listing.company or listing.provider)[:255],
                    "description": listing.description or listing.title,
                    "location": listing.location[:255],
                    "remote": listing.remote,
                    "source": Job.Source.PUBLIC_FEED,
                    "provider": listing.provider,
                    "publisher": listing.publisher[:128],
                    "posted_at": listing.posted_at,
                    "skills": job_skills,
                    "salary_min": listing.salary_min,
                    "salary_max": listing.salary_max,
                    "created_by": None,
                },
            )
            semantic = Decimal(str(round(max(0.0, min(100.0, (similarity + 1) * 50)), 2)))
            result = calculate_match(candidate, job, preference, semantic_scorer=lambda *_: semantic)
            match, _ = JobMatch.objects.update_or_create(candidate=candidate, job=job, defaults=result)
            matches.append(match)
    return matches


def _apply_sort(matches: list[JobMatch], sort: str) -> list[JobMatch]:
    if sort == SORT_DATE:
        return sorted(matches, key=lambda match: (match.job.posted_at is not None, match.job.posted_at), reverse=True)
    return matches


def find_jobs_for_resume(
    candidate: Candidate,
    parsed: dict[str, Any],
    limit: int = DEFAULT_RESULT_LIMIT,
    max_age_days: int | None = DEFAULT_MAX_AGE_DAYS,
    sort: str = SORT_RELEVANCE,
) -> dict[str, Any]:
    preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
    terms = build_search_terms(parsed, preference.preferred_roles)
    if not terms:
        raise ResumeJobSearchError("The parsed resume has no job titles or skills to search with.")

    skills = resume_skills(parsed)
    _sync_profile_skills(candidate, skills)
    location = candidate_location(candidate, parsed)
    remote_only = preference.remote_preference == JobPreference.RemotePreference.REMOTE

    listings, warnings = search_jobs(terms, location, remote_only, max_age_days)
    if not listings:
        raise ResumeJobSearchError(
            "No jobs posted in this time range matched your resume. Try a longer 'Date posted' range."
            if max_age_days
            else "No job sources returned results. Check your internet connection and try again."
        )

    matches = rank_and_store(candidate, listings, resume_profile_text(parsed), skills, limit=limit)
    matches.sort(key=lambda match: match.overall_score, reverse=True)
    matches = _apply_sort(matches, sort)
    return {
        "search_terms": terms,
        "location": location,
        "skills": skills,
        "searched_count": len(listings),
        "warnings": warnings,
        "matches": matches,
        "providers": sorted({listing.provider for listing in listings}),
        "portal_links": portal_links(terms[0], location, remote_only, max_age_days),
        "sources": provider_status(),
    }


def search_jobs_for_candidate(
    candidate: Candidate,
    query: str,
    location: str = "",
    remote_only: bool = False,
    limit: int = 30,
    max_age_days: int | None = DEFAULT_MAX_AGE_DAYS,
    sort: str = SORT_RELEVANCE,
) -> dict[str, Any]:
    """Keyword search across every job source, ranked by fit with the candidate's profile."""
    query = query.strip()
    listings, warnings = search_jobs([query], location, remote_only, max_age_days)
    listings = filter_relevant(listings, query)
    skills = [skill.skill for skill in candidate.skills.all()]
    matches = rank_and_store(candidate, listings, candidate_profile_text(candidate), skills, query=query, limit=limit)
    matches = _apply_sort(matches, sort)
    return {
        "query": query,
        "location": location,
        "searched_count": len(listings),
        "warnings": warnings,
        "matches": matches,
        "providers": sorted({listing.provider for listing in listings}),
        "portal_links": portal_links(query, location, remote_only, max_age_days),
        "sources": provider_status(),
    }
