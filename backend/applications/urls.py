from django.urls import path

from .views import ApplicationApproveView, ApplicationAssistantView, ApplicationDetailView, ApplicationListView, ApplicationPrepareView

urlpatterns = [
    path("prepare/", ApplicationPrepareView.as_view(), name="application-prepare"),
    path("", ApplicationListView.as_view(), name="application-list"),
    path("<int:pk>/", ApplicationDetailView.as_view(), name="application-detail"),
    path("<int:pk>/approve/", ApplicationApproveView.as_view(), name="application-approve"),
    path("<int:pk>/assist/", ApplicationAssistantView.as_view(), name="application-assist"),
]
