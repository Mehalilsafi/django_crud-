from django.db import connection
from django.http import JsonResponse


def healthz(request):
    connection.ensure_connection()   # raises an error if Postgres is unreachable
    return JsonResponse({"status": "ok"})


def home(request):
    return JsonResponse({"name": "Products API", "products": "/api/products/"})


def sentry_test(request):
    raise RuntimeError("Sentry test: this crash is on purpose")