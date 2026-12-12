from .base import *  # noqa: F401,F403

DEBUG = True
ALLOW_DEMO_DATA = os.environ.get("ALLOW_DEMO_DATA", "True").lower() == "true"
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# runserver creates short-lived request threads; close their DB connections
# after each request instead of accumulating persistent connections locally.
DATABASES["default"]["CONN_MAX_AGE"] = 0

# Local Vite / SPA dev origins for Django 5.2 CsrfViewMiddleware Origin check (dev only; prod.py enforces strict PUBLIC_APP_URL).
_DEV_LOCAL_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys([*CSRF_TRUSTED_ORIGINS, *_DEV_LOCAL_ORIGINS]))
CORS_ALLOWED_ORIGINS = list(dict.fromkeys([*CORS_ALLOWED_ORIGINS, *_DEV_LOCAL_ORIGINS]))
