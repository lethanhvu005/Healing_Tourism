from .base import *  # noqa: F401,F403

DEBUG = True
ALLOW_DEMO_DATA = os.environ.get("ALLOW_DEMO_DATA", "True").lower() == "true"
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# runserver creates short-lived request threads; close their DB connections
# after each request instead of accumulating persistent connections locally.
DATABASES["default"]["CONN_MAX_AGE"] = 0
