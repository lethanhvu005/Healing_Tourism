from .base import *  # noqa: F401,F403

DEBUG = False
ALLOW_DEMO_DATA = True
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Keep connections short so multi-threaded concurrency tests don't hold locks during teardown
DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
