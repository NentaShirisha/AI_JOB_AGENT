from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .google import GoogleSignInError, user_from_google, verify_access_token, verify_credential
from .serializers import RegisterSerializer, UserSerializer


def session_payload(user) -> dict:
    """Tokens plus the user, so the browser needs no extra round trip after signing in."""
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh), "user": UserSerializer(user).data}


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        # Sign the new user in directly instead of making the browser call /login/
        # (which would hash the password a second time).
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(session_payload(user), status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def delete(self, request):
        """Delete the account and everything in it. The user must type DELETE to confirm."""
        if str(request.data.get("confirm", "")).strip() != "DELETE":
            return Response({"detail": "Type DELETE to confirm."}, status=status.HTTP_400_BAD_REQUEST)
        delete_account(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


def delete_account(user) -> None:
    from jobs.models import Job
    from resumes.models import Resume

    files = [resume.file for resume in Resume.objects.filter(candidate__user=user) if resume.file]
    with transaction.atomic():
        # Jobs the user added by hand would otherwise become visible to everyone (created_by -> NULL).
        Job.objects.filter(created_by=user).delete()
        user.delete()  # cascades: Google link, profile, resumes, matches, saved jobs, applications
    for file in files:
        file.delete(save=False)


class GoogleSignInView(APIView):
    """GET: the client ID the browser needs (empty if not set up). POST: sign in with a Google ID token."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({"client_id": settings.GOOGLE_CLIENT_ID})

    def post(self, request):
        # Our own button sends an OAuth access token; Google's rendered button sends an ID token.
        access_token = request.data.get("access_token")
        credential = request.data.get("credential")
        if not (isinstance(access_token, str) and access_token) and not (isinstance(credential, str) and credential):
            return Response({"detail": "Missing Google sign-in details."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            claims = verify_access_token(access_token) if access_token else verify_credential(credential)
        except GoogleSignInError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        user, created = user_from_google(claims)
        if not user.is_active:
            return Response({"detail": "This account is disabled."}, status=status.HTTP_403_FORBIDDEN)
        payload = session_payload(user)
        payload["created"] = created
        return Response(payload, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
