from django.db import connection
from django.http import JsonResponse


class HealthCheckMiddleware:
    """Answer the hosting platform's health probe before host/HTTPS checks run.

    Platforms probe from internal addresses over plain HTTP, which ALLOWED_HOSTS and
    SECURE_SSL_REDIRECT would otherwise reject.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/api/health/":
            # "sqlite" in production means data is on a disk the host wipes on restart.
            return JsonResponse({"status": "ok", "database": connection.vendor})
        return self.get_response(request)
