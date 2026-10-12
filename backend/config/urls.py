from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from matching.views import RecommendedJobsView

admin.site.site_header = "JobWayFinder admin"
admin.site.site_title = "JobWayFinder admin"

urlpatterns = [
    path("api/health/", lambda request: JsonResponse({"status": "ok"}), name="health"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/candidate/", include("candidates.urls")),
    path("api/resumes/", include("resumes.urls")),
    path("api/jobs/", include("jobs.urls")),
    path("api/matches/", include("matching.urls")),
    path("api/recommendations/", RecommendedJobsView.as_view(), name="recommendations"),
    path("api/applications/", include("applications.urls")),
    path("api/analytics/", include("analytics.urls")),
]

# Resume files are served only via authenticated /api/resumes/{id}/file/ (not public /media/).
