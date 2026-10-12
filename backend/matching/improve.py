"""Explain a match score: what each part contributes, what is holding it back, and what to do."""

from decimal import Decimal

from jobs.models import JobPreference

from .learning import learning_resources
from .models import JobMatch
from .scoring import WEIGHTS, _experience_floor, skill_gain

LABELS = {
    "skill_score": "Skills",
    "experience_score": "Experience",
    "location_score": "Location",
    "salary_score": "Salary",
    "semantic_score": "Resume relevance",
}


def _years(value) -> str:
    number = float(value)
    return f"{number:g} year" + ("" if number == 1 else "s")


def _tip(key: str, score: Decimal, match: JobMatch, preference: JobPreference | None) -> str:
    job, candidate = match.job, match.candidate
    if score >= 100:
        return ""
    if key == "skill_score":
        if not job.skills:
            return "This posting doesn't list specific skills, so this part couldn't be scored."
        return "Learn the missing skills below to raise this part."
    if key == "experience_score":
        required = _experience_floor(job.experience_required)
        if candidate.years_of_experience is None:
            return "Your profile has no years of experience yet. Add your experience dates on your Profile."
        return f"The job asks for {_years(required)}; your profile shows {_years(candidate.years_of_experience)}."
    if key == "location_score":
        if preference and preference.remote_preference == JobPreference.RemotePreference.REMOTE:
            return "You prefer remote work and this role isn't remote. Change Preferences if you're open to office or hybrid work."
        if preference and preference.remote_preference == JobPreference.RemotePreference.ONSITE:
            return "This role is remote but you prefer on-site work. Change Preferences if remote suits you."
        places = ", ".join(preference.preferred_locations) if preference else ""
        return f"This role is in {job.location or 'another location'}" + (
            f", outside your preferred locations ({places}). Add it in Preferences if you'd relocate." if places else "."
        )
    if key == "salary_score":
        if job.salary_min is None and job.salary_max is None:
            return "The posting doesn't show a salary, so this part is scored at half."
        return "The salary is outside the range in your Preferences."
    if key == "semantic_score":
        return (
            "How closely your resume's wording matches this job. Make sure projects or experience related to "
            "this role are described on your resume, using the same terms the posting uses."
        )
    return ""


def improve_payload(match: JobMatch) -> dict:
    """Breakdown of every score part plus missing skills with learning links."""
    preference = JobPreference.objects.filter(candidate=match.candidate).first()
    factors = []
    for key, weight in WEIGHTS.items():
        score = Decimal(getattr(match, key))
        lost = (weight * (Decimal(100) - score)).quantize(Decimal("0.1"))
        factors.append({
            "key": key,
            "label": LABELS[key],
            "score": score,
            "weight": int(weight * 100),
            "points_lost": max(lost, Decimal("0")),
            "tip": _tip(key, score, match, preference),
        })
    factors.sort(key=lambda factor: factor["points_lost"], reverse=True)

    gain = skill_gain(match.job)
    missing = [{"skill": skill, "gain": gain, "resources": learning_resources(skill)} for skill in match.missing_skills]
    potential = min(Decimal("100"), match.overall_score + gain * len(missing))
    return {
        "match_id": match.id,
        "current_score": match.overall_score,
        "potential_score": potential,
        "missing": missing,
        "factors": factors,
    }
