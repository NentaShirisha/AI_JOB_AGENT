from django.urls import path

from .views import CandidateDetailView

urlpatterns = [
    path("", CandidateDetailView.as_view(), name="candidate-detail"),
]
