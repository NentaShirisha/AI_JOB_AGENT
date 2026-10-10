from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from ai.resume_parser import flatten_skills
from candidates.models import Candidate, CandidateSkill, Education, Experience


def _parse_date(value: str | None):
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            parsed = datetime.strptime(value, fmt).date()
            return parsed
        except ValueError:
            continue
    return None


def _parse_year(value: str | int | None):
    if value is None or value == "":
        return None
    try:
        year = int(str(value).strip()[:4])
        if 1950 <= year <= 2100:
            return year
    except ValueError:
        return None
    return None


def apply_parsed_profile(candidate: Candidate, parsed: dict[str, Any]) -> None:
    personal = parsed.get("personal_information") or {}
    if personal.get("name"):
        candidate.full_name = personal["name"]
    if personal.get("email"):
        candidate.email = personal["email"]
    if personal.get("phone"):
        candidate.phone = personal["phone"]
    if personal.get("location"):
        candidate.location = personal["location"]
    if personal.get("linkedin"):
        candidate.linkedin_url = personal["linkedin"]
    if personal.get("github"):
        candidate.github_url = personal["github"]
    if personal.get("portfolio"):
        candidate.portfolio_url = personal["portfolio"]

    experiences = parsed.get("experience") or []
    if experiences:
        latest = experiences[0]
        if latest.get("designation"):
            candidate.current_designation = latest["designation"]
        if latest.get("company"):
            candidate.current_company = latest["company"]

    candidate.save()

    skills = flatten_skills(parsed.get("skills") or [])
    if skills:
        CandidateSkill.objects.filter(candidate=candidate).delete()
        for skill in skills:
            CandidateSkill.objects.create(
                candidate=candidate,
                skill=skill[:128],
                category=CandidateSkill.Category.TECHNICAL,
            )

    exp_items = parsed.get("experience") or []
    if exp_items:
        Experience.objects.filter(candidate=candidate).delete()
        for item in exp_items:
            if not item.get("company") and not item.get("designation"):
                continue
            description_lines = item.get("description") or []
            description = "\n".join(description_lines) if description_lines else ""
            Experience.objects.create(
                candidate=candidate,
                company=(item.get("company") or "")[:255],
                designation=(item.get("designation") or "")[:255],
                start_date=_parse_date(item.get("start_date")),
                end_date=_parse_date(item.get("end_date")),
                description=description,
                technologies=item.get("technologies") or [],
            )

    edu_items = parsed.get("education") or []
    if edu_items:
        Education.objects.filter(candidate=candidate).delete()
        for item in edu_items:
            if not item.get("degree") and not item.get("institution"):
                continue
            Education.objects.create(
                candidate=candidate,
                degree=(item.get("degree") or "")[:255],
                institution=(item.get("institution") or "")[:255],
                specialization=(item.get("specialization") or "")[:255],
                start_year=_parse_year(item.get("start_year")),
                end_year=_parse_year(item.get("end_year")),
            )


def estimate_years_of_experience(parsed: dict[str, Any]) -> Decimal | None:
    years = []
    for item in parsed.get("experience") or []:
        start = _parse_date(item.get("start_date"))
        end = _parse_date(item.get("end_date")) or datetime.utcnow().date()
        if start:
            years.append((end - start).days / 365.25)
    if not years:
        return None
    try:
        return Decimal(str(round(max(years), 1)))
    except InvalidOperation:
        return None
