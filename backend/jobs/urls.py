from django.urls import path

from .views import (
    JobDetailView,
    JobListCreateView,
    JobPreferenceView,
    JobSearchView,
    PublicJobDiscoveryView,
    SavedJobIdsView,
    SavedJobListView,
    SaveJobView,
    SimilarJobListView,
)

urlpatterns = [
    path("preferences/", JobPreferenceView.as_view(), name="job-preferences"),
    path("search/", JobSearchView.as_view(), name="job-search"),
    path("discover/", PublicJobDiscoveryView.as_view(), name="job-discover"),
    path("saved/", SavedJobListView.as_view(), name="job-saved"),
    path("saved/ids/", SavedJobIdsView.as_view(), name="job-saved-ids"),
    path("", JobListCreateView.as_view(), name="job-list-create"),
    path("<int:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("<int:pk>/similar/", SimilarJobListView.as_view(), name="job-similar"),
    path("<int:pk>/save/", SaveJobView.as_view(), name="job-save"),
]
