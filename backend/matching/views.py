import logging
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from candidates.models import Candidate, CandidateSkill
from jobs.models import Job, JobPreference

from .exceptions import SemanticModelUnavailable
from .learning import learning_resources
from .models import JobMatch
from .scoring import calculate_match, skill_gain
from .serializers import JobMatchSerializer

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


def get_visible_job(user, pk):
    return Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=user), pk=pk).first()


class JobMatchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        job = get_visible_job(request.user, pk)
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        candidate = get_candidate(request.user)
        preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
        try:
            result = calculate_match(candidate, job, preference)
        except SemanticModelUnavailable as exc:
            logger.warning("Match scoring failed: %s", exc)
            return Response({"detail": "Something went wrong on our side. Please try again in a moment."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        match, _ = JobMatch.objects.update_or_create(
            candidate=candidate, job=job, defaults=result
        )
        return Response(JobMatchSerializer(match).data)


class JobMatchListView(generics.ListAPIView):
    serializer_class = JobMatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return JobMatch.objects.filter(candidate__user=self.request.user).select_related("job")


class RecommendedJobsView(JobMatchListView):
    def get_queryset(self):
        queryset = super().get_queryset()
        try:
            minimum_score = Decimal(self.request.query_params.get("min_score", "70"))
        except InvalidOperation:
            minimum_score = Decimal("70")
        queryset = queryset.filter(overall_score__gte=minimum_score)

        # Same "Date posted" choices as job search; hide stale listings by default.
        posted_within = self.request.query_params.get("posted_within", "30")
        if posted_within in ("1", "3", "7", "30"):
            cutoff = timezone.now() - timedelta(days=int(posted_within))
            queryset = queryset.filter(Q(job__posted_at__gte=cutoff) | Q(job__posted_at__isnull=True, job__created_by__isnull=False))

        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(job__title__icontains=search)
                | Q(job__company__icontains=search)
                | Q(job__description__icontains=search)
            )

        remote = self.request.query_params.get("remote")
        if remote == "true":
            queryset = queryset.filter(job__remote=True)
        elif remote == "false":
            queryset = queryset.filter(job__remote=False)

        candidate = get_candidate(self.request.user)
        preference = getattr(candidate, "job_preference", None)
        if preference:
            for company in preference.excluded_companies:
                queryset = queryset.exclude(job__company__iexact=company)
        return queryset


def _improve_payload(match: JobMatch) -> dict:
    gain = skill_gain(match.job)
    missing = [
        {"skill": skill, "gain": gain, "resources": learning_resources(skill)}
        for skill in match.missing_skills
    ]
    potential = min(Decimal("100"), match.overall_score + gain * len(missing))
    return {"match_id": match.id, "current_score": match.overall_score, "potential_score": potential, "missing": missing}


class MatchImproveView(APIView):
    """GET: missing skills for a job, how much each raises the fit, and where to learn it."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        match = JobMatch.objects.select_related("job").filter(pk=pk, candidate__user=request.user).first()
        if match is None:
            return Response({"detail": "Match not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(_improve_payload(match))


class MatchLearnedSkillView(APIView):
    """POST {skill}: add a skill the user has learned to their profile and re-score this job."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        match = JobMatch.objects.select_related("job", "candidate").filter(pk=pk, candidate__user=request.user).first()
        if match is None:
            return Response({"detail": "Match not found."}, status=status.HTTP_404_NOT_FOUND)
        skill = str(request.data.get("skill") or "").strip()[:128]
        if not skill:
            return Response({"detail": "Choose a skill to add."}, status=status.HTTP_400_BAD_REQUEST)

        candidate = match.candidate
        if not candidate.skills.filter(skill__iexact=skill).exists():
            CandidateSkill.objects.create(candidate=candidate, skill=skill, category=CandidateSkill.Category.TECHNICAL)

        preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
        semantic = match.semantic_score  # unchanged by a skill; avoids re-running text similarity
        result = calculate_match(candidate, match.job, preference, semantic_scorer=lambda *_: semantic)
        for field, value in result.items():
            setattr(match, field, value)
        match.save()
        return Response({"match": JobMatchSerializer(match).data, "improve": _improve_payload(match)})
