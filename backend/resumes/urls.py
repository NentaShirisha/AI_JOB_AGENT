from django.urls import path

from .views import (
    ResumeDetailView,
    ResumeFileView,
    ResumeJobsView,
    ResumeListView,
    ResumeParseView,
    ResumeProfileUpdateView,
    ResumeUploadView,
)

urlpatterns = [
    path("upload/", ResumeUploadView.as_view(), name="resume-upload"),
    path("", ResumeListView.as_view(), name="resume-list"),
    path("<int:pk>/", ResumeDetailView.as_view(), name="resume-detail"),
    path("<int:pk>/file/", ResumeFileView.as_view(), name="resume-file"),
    path("<int:pk>/parse/", ResumeParseView.as_view(), name="resume-parse"),
    path("<int:pk>/jobs/", ResumeJobsView.as_view(), name="resume-jobs"),
    path("<int:pk>/profile/", ResumeProfileUpdateView.as_view(), name="resume-profile"),
]
