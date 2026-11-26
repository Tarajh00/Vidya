"""Settings for the HTTPS deployment with a persistent Railway volume."""
import os
from pathlib import Path

from .settings import *

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = [os.environ["RAILWAY_PUBLIC_DOMAIN"]]
CSRF_TRUSTED_ORIGINS = ["https://" + ALLOWED_HOSTS[0]]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600
STATIC_URL = "/static/"
MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]
DATABASES["default"]["NAME"] = Path(os.environ["RAILWAY_VOLUME_MOUNT_PATH"]) / "vidya.sqlite3"
