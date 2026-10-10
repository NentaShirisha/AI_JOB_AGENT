from collections.abc import Iterable

from django.db.models import Q

from .models import Job


def _normalise(values: Iterable[str]) -> set[str]:
    return {str(value).strip().lower() for value in values if str(value).strip()}


def similar_jobs(job: Job, user, limit: int = 6):
    candidates = Job.objects.filter(
        Q(created_by__isnull=True) | Q(created_by=user)
    ).exclude(pk=job.pk)
    job_skills = _normalise(job.skills)
    title_words = _normalise(job.title.split())
    ranked = []
    for candidate in candidates:
        candidate_skills = _normalise(candidate.skills)
        shared_skills = job_skills & candidate_skills
        title_overlap = title_words & _normalise(candidate.title.split())
        score = len(shared_skills) * 3 + len(title_overlap)
        if candidate.company.strip().lower() == job.company.strip().lower():
            score += 1
        if score:
            ranked.append((score, candidate))
    ranked.sort(key=lambda item: (item[0], item[1].created_at), reverse=True)
    return [candidate for _, candidate in ranked[:limit]]
