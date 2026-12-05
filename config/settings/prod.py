from .base import *  # noqa: F403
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
DEBUG = False