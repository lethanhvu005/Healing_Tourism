from .base import *  # noqa: F401,F403

DEBUG = True
ALLOW_DEMO_DATA = os.environ.get("ALLOW_DEMO_DATA", "True").lower() == "true"
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
