from django.urls import path

from .views import JobMatchListView, JobMatchView, MatchImproveView, MatchLearnedSkillView

urlpatterns = [
    path("", JobMatchListView.as_view(), name="match-list"),
    path("jobs/<int:pk>/", JobMatchView.as_view(), name="job-match"),
    path("<int:pk>/improve/", MatchImproveView.as_view(), name="match-improve"),
    path("<int:pk>/learned/", MatchLearnedSkillView.as_view(), name="match-learned"),
]
