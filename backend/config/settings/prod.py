import os
from .base import *  # noqa: F401,F403
from config.production import configuration
from config.frontend import asset_headers

_deployment = configuration()
SECRET_KEY = _deployment['secret']
PUBLIC_APP_URL = _deployment['public_url']
ALLOWED_HOSTS = _deployment['hosts']
DATABASES['default'].update(_deployment['db'])
DATABASES['default']['OPTIONS']['sslmode'] = _deployment['sslmode']
CSRF_TRUSTED_ORIGINS = [PUBLIC_APP_URL]
CORS_ALLOWED_ORIGINS = []
globals().update(_deployment['payment'])
globals().update(_deployment['email'])
WEBHOOK_HMAC_SECRET = PAYMENT_WEBHOOK_SECRET_SANDBOX = ''
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if os.environ.get('TRUST_PROXY_HEADERS') == 'true' else None
USE_X_FORWARDED_HOST = False

MIDDLEWARE.insert(MIDDLEWARE.index('django.middleware.security.SecurityMiddleware') + 1, 'whitenoise.middleware.WhiteNoiseMiddleware')
MIDDLEWARE.insert(1, 'config.telemetry.RequestTimingMiddleware')
LOGGING['formatters']['structured_json'] = {'()': 'config.telemetry.SafeJsonFormatter'}
STORAGES = {'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
            'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'}}
FRONTEND_DIST = BASE_DIR / 'frontend_dist'
WHITENOISE_ROOT = FRONTEND_DIST
WHITENOISE_ADD_HEADERS_FUNCTION = asset_headers
SERVE_FRONTEND = True

DEBUG = False
ALLOW_DEMO_DATA = (
    _deployment['stage'] == 'staging'
    and os.environ.get('ALLOW_DEMO_DATA', 'false').lower() == 'true'
)


SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SECURE = True
PAYMENT_SANDBOX_ENABLED = False
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_SSL_REDIRECT = True
# Container probes use the private application socket, never accept forwarded auth.
SECURE_REDIRECT_EXEMPT = [r'^api/v1/(health/|ready/|health/ready/)$']


# Only explicitly viewer-independent public list/config views opt in.
PUBLIC_READ_CACHE_SECONDS = 15
