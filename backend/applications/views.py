import logging

from django.db import transaction
from django.http import HttpResponse
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.application_generator import ApplicationGenerator, ApplicationPreparationError
from ai.cv_generator import CVGenerator
from ai.exceptions import AIServiceError
from automation.application_assistant import ApplicationAssistant
from automation.exceptions import AutomationNotPermitted, AutomationUnavailable
from candidates.models import Candidate
from jobs.models import Job
from resumes.models import Resume

from .cv_export import filename_for, normalize_cv, to_docx, to_pdf
from .models import Application, ApplicationQuestion
from .serializers import (
    ApplicationSerializer,
    ApplicationUpdateSerializer,
)


logger = logging.getLogger(__name__)


def get_candidate(user):
    candidate, _ = Candidate.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name() or user.username,
            "email": user.email or "",
        },
    )
    return candidate


def visible_job(user, job_id):
    return Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=user), id=job_id).first()


def job_context(job):
    return {
        "title": job.title,
        "company": job.company,
        "description": job.description,
        "location": job.location,
        "skills": job.skills,
        "experience_required": job.experience_required,
    }


def generate_cv(resume, job) -> tuple[dict | None, str]:
    """Tailored CV for this job; a failure here must not lose the cover letter."""
    try:
        return CVGenerator().generate(resume.parsed_data or {}, job_context(job)), ""
    except AIServiceError as exc:
        logger.warning("CV generation failed for job %s: %s", job.pk, exc)
        return None, "We couldn't write the CV just now. Please try again in a moment."


def candidate_context(candidate):
    return {
        "name": candidate.full_name,
        "email": candidate.email,
        "phone": candidate.phone,
        "location": candidate.location,
        "links": {
            "linkedin": candidate.linkedin_url,
            "github": candidate.github_url,
            "portfolio": candidate.portfolio_url,
        },
        "years_of_experience": str(candidate.years_of_experience or ""),
        "current_designation": candidate.current_designation,
        "current_company": candidate.current_company,
        "skills": [skill.skill for skill in candidate.skills.all()],
        "experience": [
            {
                "company": item.company,
                "designation": item.designation,
                "description": item.description,
                "technologies": item.technologies,
            }
            for item in candidate.experiences.all()
        ],
        "education": [
            {
                "degree": item.degree,
                "institution": item.institution,
                "specialization": item.specialization,
            }
            for item in candidate.education.all()
        ],
    }


class ApplicationPrepareView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        job_id = request.data.get("job_id")
        if not job_id:
            return Response({"detail": "job_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        job = visible_job(request.user, job_id)
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        questions = request.data.get("questions") or []
        if not isinstance(questions, list) or any(not isinstance(item, str) or not item.strip() for item in questions):
            return Response({"detail": "questions must be a list of non-empty strings."}, status=status.HTTP_400_BAD_REQUEST)
        questions = [item.strip() for item in questions[:20]]
        candidate = get_candidate(request.user)
        resume_id = request.data.get("resume_id")
        if resume_id:
            resume = Resume.objects.filter(id=resume_id, candidate=candidate).first()
        else:
            resume = Resume.objects.filter(candidate=candidate, parse_status=Resume.ParseStatus.PARSED).first()
        if resume is None:
            return Response(
                {"detail": "Parse a resume before preparing an application."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application, _ = Application.objects.get_or_create(
            candidate=candidate,
            job=job,
            defaults={"resume": resume, "resume_version": resume.version},
        )
        application.resume = resume
        application.resume_version = resume.version
        application.status = Application.Status.PREPARING
        application.preparation_error = ""
        application.save(update_fields=["resume", "resume_version", "status", "preparation_error", "updated_at"])

        try:
            preparation = ApplicationGenerator().generate(
                candidate_context(candidate),
                {"parsed_data": resume.parsed_data, "extracted_text": resume.extracted_text[:50000]},
                job_context(job),
                questions,
            )
        except (AIServiceError, ApplicationPreparationError) as exc:
            application.status = Application.Status.PREPARING
            logger.warning("Application %s could not be prepared: %s", application.id, exc)
            message = "We couldn't prepare this application just now. Please try again in a moment."
            application.preparation_error = message
            application.save(update_fields=["status", "preparation_error", "updated_at"])
            return Response({"detail": message, "application_id": application.id}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        tailored_cv, cv_error = generate_cv(resume, job)
        with transaction.atomic():
            application.cover_letter = preparation["cover_letter"]
            application.preparation_data = {
                "resume_suggestions": preparation["resume_suggestions"],
                "relevant_projects": preparation["relevant_projects"],
                "skills_to_highlight": preparation["skills_to_highlight"],
                "tailored_cv": tailored_cv,
                "cv_error": cv_error,
            }
            application.status = Application.Status.READY_FOR_REVIEW
            application.preparation_error = ""
            application.save(update_fields=["cover_letter", "preparation_data", "status", "preparation_error", "updated_at"])
            application.questions.all().delete()
            ApplicationQuestion.objects.bulk_create([
                ApplicationQuestion(
                    application=application,
                    question=item["question"],
                    generated_answer=item["generated_answer"],
                )
                for item in preparation["answers"]
            ])

        return Response(ApplicationSerializer(application).data, status=status.HTTP_201_CREATED)


class ApplicationListView(generics.ListAPIView):
    serializer_class = ApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Application.objects.filter(candidate__user=self.request.user).prefetch_related("questions")
        status_filter = self.request.query_params.get("status", "").strip()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(job__title__icontains=search)
                | Q(job__company__icontains=search)
                | Q(notes__icontains=search)
            )
        return queryset


class ApplicationDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Application.objects.filter(candidate__user=self.request.user).prefetch_related("questions")

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ApplicationUpdateSerializer
        return ApplicationSerializer

    def retrieve(self, request, *args, **kwargs):
        return Response(ApplicationSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        application = self.get_object()
        if application.status == Application.Status.APPLIED and application.applied_at is None:
            application.applied_at = timezone.now()
            application.save(update_fields=["applied_at", "updated_at"])
        response.data = ApplicationSerializer(self.get_object()).data
        return response


class ApplicationApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        application = Application.objects.filter(pk=pk, candidate__user=request.user).first()
        if application is None:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        if application.status != Application.Status.READY_FOR_REVIEW:
            return Response({"detail": "Only applications ready for review can be approved."}, status=status.HTTP_400_BAD_REQUEST)
        application.status = Application.Status.APPROVED
        application.save(update_fields=["status", "updated_at"])
        return Response(ApplicationSerializer(application).data)


class ApplicationAssistantView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        application = Application.objects.filter(
            pk=pk, candidate__user=request.user
        ).select_related("job").first()
        if application is None:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            result = ApplicationAssistant().open_for_manual_submission(application)
        except AutomationNotPermitted as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except AutomationUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(result)


def _owned_application(request, pk):
    return Application.objects.filter(pk=pk, candidate__user=request.user).select_related("job", "resume").first()


class ApplicationCVView(APIView):
    """POST regenerates the tailored CV with AI; PUT saves the user's edits."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        application = _owned_application(request, pk)
        if application is None:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        if application.resume is None or not application.resume.parsed_data:
            return Response({"detail": "Parse a resume before generating a CV."}, status=status.HTTP_400_BAD_REQUEST)
        tailored_cv, cv_error = generate_cv(application.resume, application.job)
        if tailored_cv is None:
            return Response({"detail": cv_error}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        application.preparation_data = {**application.preparation_data, "tailored_cv": tailored_cv, "cv_error": ""}
        application.save(update_fields=["preparation_data", "updated_at"])
        return Response(ApplicationSerializer(application).data)

    def put(self, request, pk):
        application = _owned_application(request, pk)
        if application is None:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            cv = normalize_cv(request.data.get("tailored_cv"))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        application.preparation_data = {**application.preparation_data, "tailored_cv": cv, "cv_error": ""}
        application.save(update_fields=["preparation_data", "updated_at"])
        return Response(ApplicationSerializer(application).data)


class ApplicationCVDownloadView(APIView):
    """GET ?type=pdf|docx returns the saved tailored CV as a file."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        application = _owned_application(request, pk)
        if application is None:
            return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            cv = normalize_cv((application.preparation_data or {}).get("tailored_cv"))
        except ValueError:
            return Response({"detail": "Generate the CV first."}, status=status.HTTP_400_BAD_REQUEST)
        kind = request.query_params.get("type", "pdf").lower()
        if kind == "docx":
            body = to_docx(cv)
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif kind == "pdf":
            body = to_pdf(cv)
            content_type = "application/pdf"
        else:
            return Response({"detail": "type must be pdf or docx."}, status=status.HTTP_400_BAD_REQUEST)
        response = HttpResponse(body, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename_for(cv, application.job.title, kind)}"'
        return response
