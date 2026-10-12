from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied

from candidates.models import Candidate

from .models import Job, JobPreference, SavedJob
from candidates.models import Candidate

from .discovery import JobDiscoveryError
from matching.serializers import JobMatchSerializer

from .discovery_serializers import JobDiscoverySerializer, JobSearchSerializer
from .providers import provider_status
from .resume_jobs import search_jobs_for_candidate
from .serializers import JobPreferenceSerializer, JobSerializer
from .similar import similar_jobs
from .sources import get_source
from matching.tasks import calculate_job_match_task

from .tasks import import_public_jobs


def get_candidate(user):
    candidate, _ = Candidate.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name() or user.username,
            "email": user.email or "",
        },
    )
    return candidate


class JobPreferenceView(generics.RetrieveUpdateAPIView):
    serializer_class = JobPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        candidate = get_candidate(self.request.user)
        preference, _ = JobPreference.objects.get_or_create(candidate=candidate)
        return preference


class JobListCreateView(generics.ListCreateAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=self.request.user))
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(company__icontains=search)
                | Q(description__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        source = get_source(Job.Source.USER_PROVIDED)
        serializer.instance = source.create_job(serializer.validated_data, self.request.user)
        # A job you add yourself belongs on your Saved jobs page.
        SavedJob.objects.get_or_create(user=self.request.user, job=serializer.instance)


class SavedJobListView(generics.ListAPIView):
    """Only the jobs this user saved, most recently saved first."""

    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Job.objects.filter(saved_by__user=self.request.user).order_by("-saved_by__created_at")
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(company__icontains=search) | Q(description__icontains=search)
            )
        return queryset


class SavedJobIdsView(APIView):
    """Ids of saved jobs, so result lists can show which ones are already saved."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(list(SavedJob.objects.filter(user=request.user).values_list("job_id", flat=True)))


class SaveJobView(APIView):
    """POST saves a job for the current user; DELETE removes it from their saved jobs."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        job = Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=request.user), pk=pk).first()
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        _, created = SavedJob.objects.get_or_create(user=request.user, job=job)
        return Response({"saved": True}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request, pk):
        SavedJob.objects.filter(user=request.user, job_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=self.request.user))

    def perform_update(self, serializer):
        if serializer.instance.created_by_id != self.request.user.id:
            raise PermissionDenied("Only the job owner can edit this job.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.created_by_id != self.request.user.id:
            raise PermissionDenied("Only the job owner can delete this job.")
        instance.delete()


class SimilarJobListView(generics.ListAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        job = Job.objects.filter(
            Q(created_by__isnull=True) | Q(created_by=self.request.user),
            pk=self.kwargs["pk"],
        ).first()
        if job is None:
            return Job.objects.none()
        return similar_jobs(job, self.request.user)


class PublicJobDiscoveryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = JobDiscoverySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidate, _ = Candidate.objects.get_or_create(
            user=request.user,
            defaults={"full_name": request.user.get_full_name() or request.user.username, "email": request.user.email or ""},
        )
        source = serializer.validated_data["source"]
        identifier = serializer.validated_data["identifier"]
        # Fetch the board now so a wrong identifier is reported immediately.
        try:
            result = import_public_jobs(source, identifier)
        except JobDiscoveryError as exc:
            board = identifier.strip().rstrip("/").split("/")[-1]
            detail = f"Could not load the {source.title()} board '{board}'. Check the company identifier"
            if "404" in str(exc):
                detail += " (the board was not found; the company may use a different ATS)."
            else:
                detail += f". {exc}"
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        # Matching many jobs is slow, so hand it to the Celery worker when one is reachable.
        matching = "queued"
        try:
            for job_id in result["job_ids"]:
                calculate_job_match_task.apply_async((candidate.id, job_id), retry=False)
        except Exception:
            matching = "unavailable"
        return Response(
            {
                "found": len(result["job_ids"]),
                "imported": result["imported"],
                "matching": matching,
            },
            status=status.HTTP_201_CREATED,
        )


class JobSearchView(APIView):
    """Live keyword + location search across every configured job source."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        candidate = get_candidate(request.user)
        return Response(
            {
                "sources": provider_status(),
                "default_query": candidate.current_designation,
                "default_location": candidate.location,
            }
        )

    def post(self, request):
        serializer = JobSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidate = get_candidate(request.user)
        result = search_jobs_for_candidate(
            candidate,
            serializer.validated_data["query"],
            serializer.validated_data["location"].strip(),
            serializer.validated_data["remote_only"],
            max_age_days=serializer.validated_data["max_age_days"],
            sort=serializer.validated_data["sort"],
        )
        result["matches"] = JobMatchSerializer(result["matches"], many=True).data
        result["warnings"] = []  # failing sources are skipped quietly (and logged)
        return Response(result)
