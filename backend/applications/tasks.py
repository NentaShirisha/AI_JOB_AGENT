from celery import shared_task
from django.db import transaction

from ai.application_generator import ApplicationGenerator
from candidates.models import Candidate
from resumes.models import Resume

from .models import Application, ApplicationQuestion
from .views import candidate_context


@shared_task(name="applications.prepare_application")
def prepare_application_task(application_id: int, questions: list[str] | None = None) -> dict[str, int | str]:
    application = Application.objects.select_related("candidate", "job", "resume").get(pk=application_id)
    resume = application.resume or Resume.objects.filter(
        candidate=application.candidate, parse_status=Resume.ParseStatus.PARSED
    ).first()
    if resume is None:
        raise ValueError("A parsed resume is required before preparation.")
    application.status = Application.Status.PREPARING
    application.preparation_error = ""
    application.save(update_fields=["status", "preparation_error", "updated_at"])
    preparation = ApplicationGenerator().generate(
        candidate_context(application.candidate),
        {"parsed_data": resume.parsed_data, "extracted_text": resume.extracted_text[:50000]},
        {
            "title": application.job.title,
            "company": application.job.company,
            "description": application.job.description,
            "location": application.job.location,
            "skills": application.job.skills,
            "experience_required": application.job.experience_required,
        },
        questions or [],
    )
    with transaction.atomic():
        application.resume = resume
        application.resume_version = resume.version
        application.cover_letter = preparation["cover_letter"]
        application.preparation_data = {
            "resume_suggestions": preparation["resume_suggestions"],
            "relevant_projects": preparation["relevant_projects"],
            "skills_to_highlight": preparation["skills_to_highlight"],
        }
        application.status = Application.Status.READY_FOR_REVIEW
        application.save(update_fields=["resume", "resume_version", "cover_letter", "preparation_data", "status", "updated_at"])
        application.questions.all().delete()
        ApplicationQuestion.objects.bulk_create([
            ApplicationQuestion(application=application, question=item["question"], generated_answer=item["generated_answer"])
            for item in preparation["answers"]
        ])
    return {"application_id": application.id, "status": application.status}
