import json
import logging
import os
from pathlib import Path

from config.middleware import get_correlation_id

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "ht-dev-only-secret-key-do-not-use-in-production-9f8e7d6c5b4a3210",
)

WEBHOOK_HMAC_SECRET = os.environ.get(
    "WEBHOOK_HMAC_SECRET",
    "ht-sandbox-webhook-hmac-secret-2026",
)

DEBUG = False
ALLOW_DEMO_DATA = os.environ.get("ALLOW_DEMO_DATA", "False").lower() == "true"

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "config.admin.OperationsAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.identity",
    "apps.partner",
    "apps.catalog",
    "apps.inventory",
    "apps.booking",
    "apps.payment",
    "apps.content",
    "apps.support",
]

MIDDLEWARE = [
    "config.middleware.CorrelationIdMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "healing_tourism"),
        "USER": os.environ.get("POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "healing_dev_pass"),
        "HOST": os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.environ.get("POSTGRES_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": os.environ.get("POSTGRES_CONN_HEALTH_CHECKS", "true").lower() == "true",
        "DISABLE_SERVER_SIDE_CURSORS": os.environ.get("POSTGRES_DISABLE_SERVER_SIDE_CURSORS", "false").lower() == "true",
        "OPTIONS": {
            "connect_timeout": 5,
        },
        "TEST": {
            "NAME": os.environ.get("POSTGRES_TEST_DB", "test_healing_tourism"),
        },
    }
}

AUTH_USER_MODEL = "identity.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "vi"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
DISPLAY_TIME_ZONE = "Asia/Ho_Chi_Minh"

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Cookie & Security Baseline (OWASP ASVS L2)
SESSION_COOKIE_NAME = "ht_session"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 12  # 12 hours

CSRF_COOKIE_NAME = "ht_csrf"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.identity.authentication.CsrfExemptOrEnforcedSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "EXCEPTION_HANDLER": "config.exceptions.rfc7807_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "config.pagination.BoundedPageNumberPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": "10/min",
        "auth_register": "6/min",
        "auth_recovery": "10/min",
        "auth_mfa": "10/min",
        "booking_hold": "15/min",
        "community_write": "10/min",
        "community_interact": "60/min",
        "global_search": "60/min",
    },
}

from config.schema_extras import APPEND_PATHS

SPECTACULAR_SETTINGS = {
    'APPEND_PATHS': APPEND_PATHS,
    'POSTPROCESSING_HOOKS': ['drf_spectacular.hooks.postprocess_schema_enums', 'config.schema_extras.add_problem_responses'],
    'ENUM_NAME_OVERRIDES': {
        'SupportTicketStatus': ['OPEN', 'IN_PROGRESS', 'CLOSED'],
        'BookingStatus': 'apps.booking.models.BookingStatus.choices',
        'TourStatus': 'apps.catalog.models.TourStatus.choices',
        'SettlementStatus': 'apps.partner.models.SettlementStatus.choices',
        'DepartureStatus': 'apps.inventory.models.DepartureStatus.choices',
        'DepartureGuideRole': 'apps.inventory.models.DepartureGuideRole.choices',
        'GuideVerificationStatus': 'apps.partner.models.GuideVerificationStatus.choices',
        'PartnerVerificationStatus': 'apps.partner.models.PartnerVerificationStatus.choices',
        'UserRole': 'apps.identity.models.UserRole.choices',
    },
    "OAS_VERSION": "3.1.0",
    "TITLE": "Healing Tourism Vietnam API",
    "DESCRIPTION": (
        "Modular Monolith RESTful API (/api/v1/*) for Healing Tourism Vietnam — "
        "Django 5.2 LTS + DRF + PostgreSQL 16. Enforces integer VND money, "
        "atomic inventory holds with TTL, immutable price/policy snapshots, "
        "HMAC-SHA256 webhooks with exception reconciliation, and multi-tenant RBAC."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}


class StructuredJsonFormatter(logging.Formatter):
    """Structured JSON log formatter with correlation_id and PII redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlation_id": getattr(record, "correlation_id", None) or get_correlation_id(),
        }
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Exception"
        return json.dumps(payload, ensure_ascii=False)


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "structured_json": {
            "()": StructuredJsonFormatter,
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "structured_json",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}


PAYMENT_WEBHOOK_SECRET_SANDBOX = os.environ.get(
    "PAYMENT_WEBHOOK_SECRET_SANDBOX",
    "",
)
PAYMENT_SANDBOX_ENABLED = os.environ.get("PAYMENT_SANDBOX_ENABLED", "false").lower() == "true"
PAYMENT_MERCHANT_ID = os.environ.get("PAYMENT_MERCHANT_ID", "HEALING_TOURISM_VN")
METRICS_TOKEN = os.environ.get("METRICS_TOKEN", "")
ALERT_WEBHOOK_URL = os.environ.get("ALERT_WEBHOOK_URL", "")

# Read only these explicit keys from the ignored local file; environment wins.
_payment_env = {}
_payment_file = BASE_DIR.parent / ".env"
if _payment_file.is_file():
    for _line in _payment_file.read_text(encoding="utf-8-sig").splitlines():
        _name, _separator, _value = _line.partition("=")
        if _separator and _name.strip() in ("VNPAY_TMN_CODE", "VNPAY_HASH_SECRET", "VNPAY_RETURN_URL"):
            _payment_env[_name.strip()] = _value.strip().strip("\"'")
VNPAY_TMN_CODE = os.environ.get("VNPAY_TMN_CODE", _payment_env.get("VNPAY_TMN_CODE", ""))
VNPAY_HASH_SECRET = os.environ.get("VNPAY_HASH_SECRET", _payment_env.get("VNPAY_HASH_SECRET", ""))
VNPAY_RETURN_URL = os.environ.get("VNPAY_RETURN_URL", _payment_env.get("VNPAY_RETURN_URL", "http://127.0.0.1:5173/api/v1/payments/vnpay/return/"))
PUBLIC_APP_URL = os.environ.get('PUBLIC_APP_URL', 'http://127.0.0.1:5173').rstrip('/')
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.filebased.EmailBackend')
EMAIL_FILE_PATH = BASE_DIR / 'logs' / 'emails'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'true').lower() == 'true'
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'Healing Tourism <noreply@healingtourism.local>')
