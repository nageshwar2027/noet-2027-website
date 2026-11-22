from django.http import JsonResponse
from django.db import connection


class HealthCheckMiddleware:
    """
    Handles /health/ probes before SecurityMiddleware and CommonMiddleware
    validate ALLOWED_HOSTS. This allows container orchestration health checks
    (Railway internal probes, etc.) to succeed without requiring wildcard
    ALLOWED_HOSTS in production.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in ("/health/", "/health"):
            if request.GET.get("db") == "1":
                try:
                    connection.ensure_connection()
                    return JsonResponse({"status": "ok", "database": "ok"})
                except Exception:
                    # Generic status only; never reveal connection strings or error traces
                    return JsonResponse(
                        {"status": "error", "database": "unavailable"}, status=503
                    )
            return JsonResponse({"status": "ok"})
        return self.get_response(request)
