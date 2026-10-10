from rest_framework import generics, permissions

from .models import Candidate
from .serializers import CandidateSerializer


class CandidateDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = CandidateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        candidate, _ = Candidate.objects.get_or_create(
            user=self.request.user,
            defaults={
                "full_name": self.request.user.get_full_name() or self.request.user.username,
                "email": self.request.user.email or "",
            },
        )
        return candidate
