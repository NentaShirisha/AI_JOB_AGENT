from celery import shared_task

from candidates.models import Candidate
from jobs.models import Job, JobPreference

from .models import JobMatch
from .scoring import calculate_match


@shared_task(name="matching.calculate_job_match")
def calculate_job_match_task(candidate_id: int, job_id: int) -> dict[str, int | str]:
    candidate = Candidate.objects.get(pk=candidate_id)
    job = Job.objects.get(pk=job_id)
    preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
    result = calculate_match(candidate, job, preference)
    match, _ = JobMatch.objects.update_or_create(
        candidate=candidate, job=job, defaults=result
    )
    return {"match_id": match.id, "overall_score": str(match.overall_score)}
