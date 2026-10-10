from django.urls import path

from .views import (
    JobDetailView,
    JobListCreateView,
    JobPreferenceView,
    JobSearchView,
    PublicJobDiscoveryView,
    SimilarJobListView,
)

urlpatterns = [
    path("preferences/", JobPreferenceView.as_view(), name="job-preferences"),
    path("search/", JobSearchView.as_view(), name="job-search"),
    path("discover/", PublicJobDiscoveryView.as_view(), name="job-discover"),
    path("", JobListCreateView.as_view(), name="job-list-create"),
    path("<int:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("<int:pk>/similar/", SimilarJobListView.as_view(), name="job-similar"),
]
