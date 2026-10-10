from celery import shared_task

from matching.tasks import calculate_job_match_task

from .discovery import get_discovery_source
from .models import Job
from .providers import strip_html
from .resume_jobs import COMMON_SKILLS, _skill_pattern


def _listing_skills(payload: dict) -> list[str]:
    if payload.get("skills"):
        return payload["skills"]
    text = f"{payload.get('title', '')}\n{payload.get('description', '')}".lower()
    return sorted({skill for skill in COMMON_SKILLS if _skill_pattern(skill).search(text)})


def import_public_jobs(source_name: str, identifier: str) -> dict[str, object]:
    """Fetch a public board and upsert its listings. Raises JobDiscoveryError on failure."""
    source = get_discovery_source(source_name)
    imported = 0
    job_ids = []
    for payload in source.discover(identifier):
        url = payload.get("url", "")
        if not url:
            continue
        # Greenhouse returns HTML-escaped HTML; store readable text.
        payload["description"] = strip_html(strip_html(payload.get("description", ""))) or payload.get("title", "")
        payload["skills"] = _listing_skills(payload)
        job, created = Job.objects.update_or_create(
            url=url,
            defaults={**payload, "source": source.source, "created_by": None},
        )
        if created:
            imported += 1
        job_ids.append(job.id)
    return {"source": source_name, "imported": imported, "job_ids": job_ids}


@shared_task(name="jobs.discover_public_jobs")
def discover_public_jobs_task(source_name: str, identifier: str, candidate_id: int | None = None) -> dict[str, object]:
    result = import_public_jobs(source_name, identifier)
    if candidate_id:
        for job_id in result["job_ids"]:
            calculate_job_match_task.delay(candidate_id, job_id)
    return result
