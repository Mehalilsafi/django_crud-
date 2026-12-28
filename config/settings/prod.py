import sentry_sdk
from .base import *  # noqa: F403

# Production behaviour, used by staging AND production (values differ via env vars).
DEBUG = False

# Render tells the container its public hostname (e.g. myapp.onrender.com).
RENDER_EXTERNAL_HOSTNAME = env("RENDER_EXTERNAL_HOSTNAME", default=None)
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Uploads (media) go to the Supabase bucket through the S3 API.
STORAGES = {
    **STORAGES,
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": env("S3_BUCKET_NAME"),
            "endpoint_url": env("S3_ENDPOINT_URL"),
            "region_name": env("S3_REGION"),
            "access_key": env("S3_ACCESS_KEY_ID"),
            "secret_key": env("S3_SECRET_ACCESS_KEY"),
            "custom_domain": env("S3_PUBLIC_DOMAIN"),
            "addressing_style": "path",
            "querystring_auth": False,
            "default_acl": None,
            "file_overwrite": False,
        },
    },
}

# HTTPS — on by default. Only the local prod test (plain http://localhost) turns it off.
HTTPS_ONLY = env.bool("HTTPS_ONLY", default=True)

# Render's proxy decrypts HTTPS and forwards plain HTTP + "X-Forwarded-Proto: https".
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = HTTPS_ONLY  # http:// -> https://
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]  # health checks may come over plain http
SESSION_COOKIE_SECURE = HTTPS_ONLY  # login cookie only sent over HTTPS
CSRF_COOKIE_SECURE = HTTPS_ONLY  # anti-forgery cookie only sent over HTTPS
SECURE_HSTS_SECONDS = 3600 if HTTPS_ONLY else 0  # browsers: "only HTTPS for 1 hour"
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

SENTRY_DSN = env("SENTRY_DSN", default="")
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=env("SENTRY_ENVIRONMENT"),  
        release=env("RENDER_GIT_COMMIT", default=None),  
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "cookies": {"mode": "off"},
            "http_headers": {"request": {"mode": "denylist", "terms": ["forwarded", "-ip"]}},
            "stack_frame_variables": False,
            "database_query_data": False,
        },
    )