from celery import shared_task
from django.db import transaction

from ai.exceptions import AIServiceError, ResumeParseError
from ai.resume_parser import ResumeParser

from .models import Resume
from .profile_sync import apply_parsed_profile, estimate_years_of_experience


@shared_task(bind=True, name="resumes.parse_resume")
def parse_resume_task(self, resume_id: int) -> dict[str, int | str]:
    resume = Resume.objects.select_related("candidate").get(pk=resume_id)
    if not resume.text_extracted or not resume.extracted_text:
        raise ValueError("Resume text must be extracted before parsing.")
    resume.parse_status = Resume.ParseStatus.PARSING
    resume.parse_error = ""
    resume.save(update_fields=["parse_status", "parse_error", "updated_at"])
    try:
        parsed = ResumeParser().parse(resume.extracted_text)
        with transaction.atomic():
            resume.parsed_data = parsed
            resume.parse_status = Resume.ParseStatus.PARSED
            resume.parse_error = ""
            resume.save(update_fields=["parsed_data", "parse_status", "parse_error", "updated_at"])
            apply_parsed_profile(resume.candidate, parsed)
            years = estimate_years_of_experience(parsed)
            if years is not None:
                resume.candidate.years_of_experience = years
                resume.candidate.save(update_fields=["years_of_experience", "updated_at"])
    except (AIServiceError, ResumeParseError) as exc:
        resume.parse_status = Resume.ParseStatus.FAILED
        resume.parse_error = str(exc)
        resume.save(update_fields=["parse_status", "parse_error", "updated_at"])
        raise
    return {"resume_id": resume.id, "status": resume.parse_status}
