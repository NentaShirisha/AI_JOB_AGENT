import logging

from django.db import transaction
from django.utils import timezone
from django.http import FileResponse, Http404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.exceptions import AIServiceError
from ai.resume_parser import ResumeParser
from candidates.models import Candidate
from jobs.discovery_serializers import JobSearchFiltersSerializer
from jobs.providers import provider_status
from jobs.resume_jobs import ResumeJobSearchError, find_jobs_for_resume
from matching.exceptions import SemanticModelUnavailable
from matching.models import JobMatch
from matching.serializers import JobMatchSerializer

from .extraction import extract_resume_text
from .exceptions import (
    CorruptedDocumentError,
    EmptyDocumentError,
    FileTooLargeError,
    ScannedPDFError,
    UnsupportedFileTypeError,
)
from .models import Resume
from .permissions import IsResumeOwner
from .profile_sync import apply_parsed_profile, estimate_years_of_experience
from .serializers import (
    ResumeDetailSerializer,
    ResumeListSerializer,
    ResumeProfileUpdateSerializer,
    ResumeUploadSerializer,
)
from .validators import validate_upload


logger = logging.getLogger(__name__)

READ_RETRY = "We couldn't read your resume just now. Please try again in a moment."


def _get_candidate(user) -> Candidate:
    candidate, _ = Candidate.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name() or user.username,
            "email": user.email or "",
        },
    )
    return candidate


class ResumeUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ResumeUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data["file"]
        content = upload.read()
        upload.seek(0)
        candidate = _get_candidate(request.user)

        try:
            validate_upload(upload.name, content)
        except FileTooLargeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        except UnsupportedFileTypeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        last_version = (
            Resume.objects.filter(candidate=candidate).order_by("-version").first()
        )
        version = (last_version.version + 1) if last_version else 1

        resume = Resume.objects.create(
            candidate=candidate,
            file=upload,
            original_filename=upload.name,
            version=version,
        )

        try:
            text, warning = extract_resume_text(upload.name, content)
            resume.extracted_text = text
            resume.text_extracted = True
            resume.extraction_warning = warning or ""
            resume.extraction_error = ""
            resume.save(
                update_fields=[
                    "extracted_text",
                    "text_extracted",
                    "extraction_warning",
                    "extraction_error",
                    "updated_at",
                ]
            )
        except ScannedPDFError as exc:
            resume.text_extracted = False
            resume.extraction_error = str(exc)
            resume.save(update_fields=["text_extracted", "extraction_error", "updated_at"])
        except (CorruptedDocumentError, EmptyDocumentError) as exc:
            resume.delete()
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            resume.delete()
            return Response(
                {"detail": "Could not process the uploaded file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ResumeDetailSerializer(resume).data,
            status=status.HTTP_201_CREATED,
        )


class ResumeListView(generics.ListAPIView):
    serializer_class = ResumeListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Resume.objects.filter(candidate__user=self.request.user)


class ResumeDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = ResumeDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsResumeOwner]

    def get_queryset(self):
        return Resume.objects.filter(candidate__user=self.request.user)

    def perform_destroy(self, instance):
        if instance.file:
            instance.file.delete(save=False)
        instance.delete()


class ResumeFileView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsResumeOwner]

    def get_object(self, request, pk):
        try:
            resume = Resume.objects.select_related("candidate__user").get(pk=pk)
        except Resume.DoesNotExist as exc:
            raise Http404 from exc
        self.check_object_permissions(request, resume)
        return resume

    def get(self, request, pk):
        resume = self.get_object(request, pk)
        if not resume.file:
            raise Http404
        return FileResponse(
            resume.file.open("rb"),
            as_attachment=False,
            filename=resume.original_filename,
        )


class ResumeParseView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsResumeOwner]

    def post(self, request, pk):
        try:
            resume = Resume.objects.select_related("candidate").get(pk=pk)
        except Resume.DoesNotExist:
            return Response({"detail": "Resume not found."}, status=status.HTTP_404_NOT_FOUND)

        if resume.candidate.user_id != request.user.id:
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        if not resume.text_extracted or not resume.extracted_text:
            return Response(
                {
                    "detail": resume.extraction_error
                    or "Text must be extracted before AI parsing."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        resume.parse_status = Resume.ParseStatus.PARSING
        resume.parse_error = ""
        resume.save(update_fields=["parse_status", "parse_error", "updated_at"])

        parser = ResumeParser()
        try:
            parsed = parser.parse(resume.extracted_text)
        except AIServiceError as exc:
            # The technical reason goes to the log; the user gets a calm, actionable message.
            logger.warning("Resume %s could not be parsed: %s", resume.pk, exc)
            resume.parse_status = Resume.ParseStatus.FAILED
            resume.parse_error = READ_RETRY
            resume.save(update_fields=["parse_status", "parse_error", "updated_at"])
            return Response({"detail": READ_RETRY}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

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

        return Response(ResumeDetailSerializer(resume).data)


class ResumeProfileUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsResumeOwner]

    def put(self, request, pk):
        try:
            resume = Resume.objects.select_related("candidate").get(pk=pk)
        except Resume.DoesNotExist:
            return Response({"detail": "Resume not found."}, status=status.HTTP_404_NOT_FOUND)

        if resume.candidate.user_id != request.user.id:
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        serializer = ResumeProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        parsed = serializer.validated_data["parsed_data"]

        with transaction.atomic():
            resume.parsed_data = parsed
            if resume.parse_status == Resume.ParseStatus.NOT_STARTED:
                resume.parse_status = Resume.ParseStatus.PARSED
            resume.save(update_fields=["parsed_data", "parse_status", "updated_at"])
            apply_parsed_profile(resume.candidate, parsed)

        return Response(ResumeDetailSerializer(resume).data)


def _saved_search_response(resume) -> dict:
    """Rebuild the response for the resume's last search from the stored match ids."""
    saved = resume.last_job_search or {}
    ids = saved.get("match_ids") or []
    by_id = {
        match.id: match
        for match in JobMatch.objects.filter(id__in=ids, candidate=resume.candidate).select_related("job")
    }
    matches = [by_id[match_id] for match_id in ids if match_id in by_id]
    return {
        "resume_id": resume.id,
        "search_terms": saved.get("search_terms", []),
        "skills": saved.get("skills", []),
        "searched_count": saved.get("searched_count", 0),
        "providers": saved.get("providers", []),
        "warnings": [],
        "location": saved.get("location", ""),
        "portal_links": saved.get("portal_links", []),
        "sources": provider_status(),
        "filters": saved.get("filters", {}),
        "searched_at": saved.get("searched_at"),
        "matches": JobMatchSerializer(matches, many=True).data,
    }


class ResumeJobsView(APIView):
    """POST searches live job sources for a resume; GET returns that resume's last search."""

    permission_classes = [permissions.IsAuthenticated, IsResumeOwner]

    def get(self, request, pk):
        resume = Resume.objects.select_related("candidate").filter(pk=pk, candidate__user=request.user).first()
        if resume is None:
            return Response({"detail": "Resume not found."}, status=status.HTTP_404_NOT_FOUND)
        if not resume.last_job_search:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(_saved_search_response(resume))

    def post(self, request, pk):
        resume = Resume.objects.select_related("candidate").filter(
            pk=pk, candidate__user=request.user
        ).first()
        if resume is None:
            return Response({"detail": "Resume not found."}, status=status.HTTP_404_NOT_FOUND)
        if resume.parse_status != Resume.ParseStatus.PARSED or not resume.parsed_data:
            return Response(
                {"detail": "Parse the resume with AI before searching for jobs."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        filters = JobSearchFiltersSerializer(data=request.data)
        filters.is_valid(raise_exception=True)
        try:
            result = find_jobs_for_resume(
                resume.candidate,
                resume.parsed_data,
                max_age_days=filters.validated_data["max_age_days"],
                sort=filters.validated_data["sort"],
            )
        except SemanticModelUnavailable as exc:
            logger.warning("Job ranking failed: %s", exc)
            return Response({"detail": "Something went wrong on our side. Please try again in a moment."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ResumeJobSearchError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        resume.last_job_search = {
            "search_terms": result["search_terms"],
            "skills": result["skills"],
            "searched_count": result["searched_count"],
            "providers": result["providers"],
            "location": result["location"],
            "portal_links": result["portal_links"],
            "filters": {key: filters.validated_data[key] for key in ("posted_within", "sort")},
            "searched_at": timezone.now().isoformat(),
            "match_ids": [match.id for match in result["matches"]],
        }
        resume.save(update_fields=["last_job_search", "updated_at"])
        return Response(_saved_search_response(resume))
