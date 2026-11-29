from django.db import connection
from django.http import JsonResponse


def healthz(request):
    connection.ensure_connection()   # raises an error if Postgres is unreachable
    return JsonResponse({"status": "ok"})