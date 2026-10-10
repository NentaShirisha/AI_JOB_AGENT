from django.db.models import Q
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application
from candidates.models import Candidate
from jobs.models import Job
from matching.models import JobMatch

from .serializers import AnalyticsSerializer


class AnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        candidate, _ = Candidate.objects.get_or_create(
            user=request.user,
            defaults={"full_name": request.user.get_full_name() or request.user.username, "email": request.user.email or ""},
        )
        applications = Application.objects.filter(candidate=candidate)
        prepared_statuses = {
            Application.Status.PREPARING,
            Application.Status.READY_FOR_REVIEW,
            Application.Status.APPROVED,
            Application.Status.APPLIED,
            Application.Status.UNDER_REVIEW,
            Application.Status.INTERVIEW,
            Application.Status.REJECTED,
            Application.Status.SELECTED,
        }
        submitted = applications.filter(status__in=[Application.Status.APPLIED, Application.Status.UNDER_REVIEW, Application.Status.INTERVIEW, Application.Status.REJECTED, Application.Status.SELECTED]).count()
        interviews = applications.filter(status__in=[Application.Status.INTERVIEW, Application.Status.SELECTED]).count()
        data = {
            "jobs_discovered": Job.objects.filter(Q(created_by__isnull=True) | Q(created_by=request.user)).count(),
            "jobs_matched": JobMatch.objects.filter(candidate=candidate).count(),
            "high_matches": JobMatch.objects.filter(candidate=candidate, overall_score__gte=70).count(),
            "applications_prepared": applications.filter(status__in=prepared_statuses).count(),
            "applications_submitted": submitted,
            "interviews": interviews,
            "rejections": applications.filter(status=Application.Status.REJECTED).count(),
            "offers": applications.filter(status=Application.Status.SELECTED).count(),
            "response_rate": round((submitted / applications.count()) * 100, 2) if applications.count() else 0.0,
            "interview_rate": round((interviews / submitted) * 100, 2) if submitted else 0.0,
            "status_breakdown": {status: applications.filter(status=status).count() for status, _ in Application.Status.choices},
        }
        return Response(AnalyticsSerializer(data).data)
