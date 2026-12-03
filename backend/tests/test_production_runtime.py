"""Deployment failures, public HTML delivery and private boundary regression."""
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
import pytest
from django.core.exceptions import ImproperlyConfigured
from django.db import DatabaseError
from django.test import Client, override_settings
from django.urls import re_path
from apps.content.models import ContentEntry
from config.frontend import frontend, index_document
from config.production import configuration


def test_deployment_logs_exclude_token_query_and_third_party_error_messages():
    import logging
    from django.test import RequestFactory
    from django.http import HttpResponse
    from config.telemetry import SafeJsonFormatter, RequestTimingMiddleware
    formatter = SafeJsonFormatter()
    record = logging.LogRecord('django.request', logging.ERROR, '', 0, 'password=private token=private@example.test', (), None)
    encoded = formatter.format(record)
    assert 'private' not in encoded and 'password' not in encoded
    request = RequestFactory().get('/reset-password?token=private-reset-token')
    with patch('config.telemetry.logging.getLogger') as logger:
        RequestTimingMiddleware(lambda _: HttpResponse(status=503))(request)
    fields = logger.return_value.info.call_args.kwargs['extra']
    assert fields['status'] == 503 and fields['duration_ms'] >= 0 and fields['route'] == 'unmatched'
    assert 'private-reset-token' not in json.dumps(fields)


@pytest.fixture
def deployment_env(monkeypatch):
    values = {'DEPLOYMENT_STAGE': 'production', 'PUBLIC_APP_URL': 'https://travel.example.test',
              'DJANGO_ALLOWED_HOSTS': 'travel.example.test', 'DJANGO_SECRET_KEY': secrets.token_urlsafe(48),
              'POSTGRES_DB': 'deployment_test', 'POSTGRES_USER': 'deployment_user',
              'POSTGRES_PASSWORD': secrets.token_urlsafe(24), 'POSTGRES_HOST': 'private-db', 'POSTGRES_SSLMODE': 'require',
              'PAYMENT_DEPLOYMENT_MODE': 'disabled', 'EMAIL_HOST': 'smtp.example.test',
              'EMAIL_HOST_USER': 'mailer', 'EMAIL_HOST_PASSWORD': secrets.token_urlsafe(24),
              'DEFAULT_FROM_EMAIL': 'noreply@travel.example.test'}
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return values


@pytest.mark.parametrize('key', ['DJANGO_SECRET_KEY', 'POSTGRES_DB', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_HOST',
                                'POSTGRES_SSLMODE', 'PUBLIC_APP_URL', 'DJANGO_ALLOWED_HOSTS', 'EMAIL_HOST_PASSWORD', 'PAYMENT_DEPLOYMENT_MODE'])
def test_missing_deployment_input_fails_without_fallback(deployment_env, monkeypatch, key):
    monkeypatch.delenv(key)
    with pytest.raises(ImproperlyConfigured, match=key):
        configuration()


@pytest.mark.parametrize('key,value', [('DJANGO_SECRET_KEY', 'ht-dev-only-secret-key-do-not-use-in-production-9f8e7d6c5b4a3210'),
    ('POSTGRES_PASSWORD', 'change-me-local-postgres-password'), ('PUBLIC_APP_URL', 'http://travel.example.test'),
    ('PUBLIC_APP_URL', 'https://user:password@travel.example.test'), ('DJANGO_ALLOWED_HOSTS', '*'),
    ('DJANGO_ALLOWED_HOSTS', 'wrong.example.test'), ('PAYMENT_DEPLOYMENT_MODE', 'vnpay_sandbox'),
    ('PAYMENT_DEPLOYMENT_MODE', 'live'), ('EMAIL_HOST', 'localhost')])
def test_unsafe_deployment_values_fail_without_echoing_secrets(deployment_env, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(ImproperlyConfigured) as error:
        configuration()
    if key.endswith('PASSWORD') or key == 'DJANGO_SECRET_KEY':
        assert value not in str(error.value)


def test_staging_provider_requires_explicit_credentials_and_same_origin(deployment_env, monkeypatch):
    monkeypatch.setenv('DEPLOYMENT_STAGE', 'staging')
    monkeypatch.setenv('PAYMENT_DEPLOYMENT_MODE', 'vnpay_sandbox')
    monkeypatch.delenv('VNPAY_TMN_CODE', raising=False)
    with pytest.raises(ImproperlyConfigured, match='VNPAY_TMN_CODE'):
        configuration()
    monkeypatch.setenv('VNPAY_TMN_CODE', 'test-merchant')
    monkeypatch.setenv('VNPAY_HASH_SECRET', secrets.token_urlsafe(32))
    monkeypatch.setenv('VNPAY_RETURN_URL', 'https://wrong.example.test/api/v1/payments/vnpay/return/')
    with pytest.raises(ImproperlyConfigured, match='VNPAY_RETURN_URL'):
        configuration()
    monkeypatch.setenv('VNPAY_RETURN_URL', deployment_env['PUBLIC_APP_URL'] + '/api/v1/payments/vnpay/return/')
    assert configuration()['payment']['VNPAY_TMN_CODE'] == 'test-merchant'


def test_production_settings_pass_django_deployment_checks_and_disable_fallbacks(deployment_env):
    backend = Path(__file__).resolve().parents[1]
    env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'config.settings.prod'}
    result = subprocess.run([sys.executable, 'manage.py', 'check', '--deploy', '--fail-level', 'WARNING'], cwd=backend, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    code = "from django.conf import settings as s; import json; print(json.dumps([s.DEBUG,s.ALLOW_DEMO_DATA,s.PAYMENT_SANDBOX_ENABLED,bool(s.VNPAY_TMN_CODE),s.SESSION_COOKIE_SECURE,s.CSRF_COOKIE_SECURE,s.SECURE_SSL_REDIRECT,s.CSRF_TRUSTED_ORIGINS,s.CORS_ALLOWED_ORIGINS]))"
    result = subprocess.run([sys.executable, '-c', code], cwd=backend, env=env, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [False, False, False, False, True, True, True, [deployment_env['PUBLIC_APP_URL']], []]


@pytest.mark.django_db
def test_built_html_uses_db_metadata_escapes_scripts_and_handles_private_missing_and_db_failure(tmp_path):
    (tmp_path / 'index.html').write_text('<html><head><title>Build title</title></head><body><div id="root"></div><script type="module" src="/assets/app.js"></script></body></html>', encoding='utf-8')
    ContentEntry.objects.create(kind='POST', slug='deployed-post', status='PUBLISHED', title='A <script>alert(1)</script>', summary='Safe metadata')
    routes = ModuleType('production_test_routes')
    routes.urlpatterns = [re_path(r'^(?P<path>.*)$', frontend)]
    with override_settings(ROOT_URLCONF=routes, FRONTEND_DIST=tmp_path, PUBLIC_APP_URL='https://travel.example.test'):
        client = Client()
        response = client.get('/blog/deployed-post')
        html = response.content.decode()
        assert response.status_code == 200
        assert '<script>alert(1)</script>' not in html and '&lt;script&gt;' in html
        assert '\\u003cscript' in html and '/assets/app.js' in html
        assert 'no-store' in response['Cache-Control'] and 'unsafe-inline' not in response['Content-Security-Policy'].split('style-src')[0]
        assert client.get('/profile')['X-Robots-Tag'] == 'noindex,nofollow'
        assert client.get('/blog/missing').status_code == 404
        assert client.get('/api/v1/missing/').status_code == 404
        assert client.get('/assets/missing.js').status_code == 404
        assert client.post('/tours').status_code == 405
        with patch('apps.catalog.seo.metadata_for_path', side_effect=DatabaseError):
            failed = client.get('/')
        assert failed.status_code == 503 and failed['X-Robots-Tag'] == 'noindex,nofollow'
    index_document.cache_clear()
