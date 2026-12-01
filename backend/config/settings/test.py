from .base import *  # noqa: F401,F403

DEBUG = False
ALLOW_DEMO_DATA = True
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
PAYMENT_SANDBOX_ENABLED = True
VNPAY_TMN_CODE = VNPAY_HASH_SECRET = ""  # Never use local merchant credentials in tests.
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
PAYMENT_WEBHOOK_SECRET_SANDBOX = "synthetic-test-webhook-signing-key-not-for-deployment"

# Keep connections short so multi-threaded concurrency tests don't hold locks during teardown
DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
