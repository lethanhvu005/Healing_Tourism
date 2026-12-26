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
from config.frontend import asset_headers, frontend, index_document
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
    monkeypatch.delenv('RENDER', raising=False)
    monkeypatch.delenv('RENDER_EXTERNAL_HOSTNAME', raising=False)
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


def test_render_platform_host_is_allowed_without_trusting_forwarded_hosts(deployment_env, monkeypatch):
    from django.test import RequestFactory
    from django.core.exceptions import DisallowedHost
    monkeypatch.setenv('RENDER', 'true')
    monkeypatch.setenv('RENDER_EXTERNAL_HOSTNAME', 'healing-tourism.onrender.com')
    configured = configuration()
    assert configured['hosts'] == ['travel.example.test', 'healing-tourism.onrender.com']
    assert configured['public_url'] == deployment_env['PUBLIC_APP_URL']
    with override_settings(ALLOWED_HOSTS=configured['hosts'], USE_X_FORWARDED_HOST=False):
        factory = RequestFactory()
        assert factory.get('/', HTTP_HOST='healing-tourism.onrender.com').get_host() == 'healing-tourism.onrender.com'
        with pytest.raises(DisallowedHost):
            factory.get('/', HTTP_HOST='unrelated.onrender.com', HTTP_X_FORWARDED_HOST='healing-tourism.onrender.com').get_host()


def test_render_host_does_not_relax_canonical_origin_guard(deployment_env, monkeypatch):
    monkeypatch.setenv('RENDER', 'true')
    monkeypatch.setenv('RENDER_EXTERNAL_HOSTNAME', 'healing-tourism.onrender.com')
    monkeypatch.setenv('DJANGO_ALLOWED_HOSTS', 'wrong.example.test')
    with pytest.raises(ImproperlyConfigured, match='DJANGO_ALLOWED_HOSTS'):
        configuration()


def test_render_host_is_ignored_outside_render_and_absent_for_workers(deployment_env, monkeypatch):
    monkeypatch.setenv('RENDER_EXTERNAL_HOSTNAME', 'untrusted.example.test')
    assert configuration()['hosts'] == ['travel.example.test']
    monkeypatch.setenv('RENDER', 'true')
    monkeypatch.delenv('RENDER_EXTERNAL_HOSTNAME')
    assert configuration()['hosts'] == ['travel.example.test']


@pytest.mark.parametrize('hostname', ['*.onrender.com', 'https://healing-tourism.onrender.com',
                                    'healing-tourism.onrender.com.evil.test', 'user:password@host.onrender.com'])
def test_render_host_rejects_unsafe_platform_values(deployment_env, monkeypatch, hostname):
    monkeypatch.setenv('RENDER', 'true')
    monkeypatch.setenv('RENDER_EXTERNAL_HOSTNAME', hostname)
    with pytest.raises(ImproperlyConfigured, match='RENDER_EXTERNAL_HOSTNAME') as error:
        configuration()
    assert hostname not in str(error.value)


def test_disallowed_host_log_explains_runtime_allowlist_without_request_secrets(monkeypatch):
    import io
    import logging
    from django.http import HttpResponse
    from config.telemetry import SafeJsonFormatter
    routes = ModuleType('host_diagnostics_routes')
    routes.urlpatterns = [re_path(r'^$', lambda request: HttpResponse('ok'))]
    monkeypatch.setenv('RENDER_EXTERNAL_HOSTNAME', 'healing-tourism.onrender.com')
    logger = logging.getLogger('django.security.DisallowedHost')
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(SafeJsonFormatter())
    logger.addHandler(handler)
    try:
        with override_settings(ROOT_URLCONF=routes, ALLOWED_HOSTS=['configured.example.test'],
                               USE_X_FORWARDED_HOST=False, MIDDLEWARE=['django.middleware.common.CommonMiddleware']):
            response = Client().get('/?token=private-reset-token', HTTP_HOST='healing-tourism.onrender.com',
                                    HTTP_AUTHORIZATION='Bearer private-auth', HTTP_COOKIE='sessionid=private-cookie',
                                    HTTP_X_FORWARDED_HOST='user:private-password@host.test')
            assert response.status_code == 400
    finally:
        logger.removeHandler(handler)
    encoded = stream.getvalue()
    result = json.loads(encoded)
    assert result['event'] == 'disallowed_host'
    assert result['requestHost'] == result['renderHostname'] == 'healing-tourism.onrender.com'
    assert result['allowedHosts'] == ['configured.example.test']
    assert result['forwardedHost'] == '[redacted-or-missing]'
    assert result['useForwardedHost'] is False
    assert 'private-' not in encoded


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


def test_production_settings_pass_django_deployment_checks_and_disable_fallbacks(deployment_env, monkeypatch):
    monkeypatch.setenv('ALLOW_DEMO_DATA', 'true')  # Production must ignore the staging opt-in.
    backend = Path(__file__).resolve().parents[1]
    env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'config.settings.prod'}
    result = subprocess.run([sys.executable, 'manage.py', 'check', '--deploy', '--fail-level', 'WARNING'], cwd=backend, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    code = "from django.conf import settings as s; import json; print(json.dumps([s.DEBUG,s.ALLOW_DEMO_DATA,s.PAYMENT_SANDBOX_ENABLED,bool(s.VNPAY_TMN_CODE),s.SESSION_COOKIE_SECURE,s.CSRF_COOKIE_SECURE,s.SECURE_SSL_REDIRECT,s.CSRF_TRUSTED_ORIGINS,s.CORS_ALLOWED_ORIGINS]))"
    result = subprocess.run([sys.executable, '-c', code], cwd=backend, env=env, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [False, False, False, False, True, True, True, [deployment_env['PUBLIC_APP_URL']], []]


@pytest.mark.parametrize('flag,expected', [(None, False), ('false', False), ('true', True)])
def test_demo_catalog_requires_explicit_staging_opt_in(deployment_env, monkeypatch, flag, expected):
    monkeypatch.setenv('DEPLOYMENT_STAGE', 'staging')
    monkeypatch.delenv('ALLOW_DEMO_DATA', raising=False)
    if flag is not None:
        monkeypatch.setenv('ALLOW_DEMO_DATA', flag)
    env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'config.settings.prod'}
    code = 'from django.conf import settings as s; import json; print(json.dumps([s.ALLOW_DEMO_DATA,s.DEBUG,s.PAYMENT_SANDBOX_ENABLED]))'
    result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).resolve().parents[1],
                            env=env, text=True, capture_output=True, check=True)
    assert json.loads(result.stdout) == [expected, False, False]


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
        assert 'as="fetch"' not in html
        home = client.get('/').content.decode()
        assert 'as="fetch" crossorigin="use-credentials" href="/api/v1/catalog/tours/?pageSize=6"' in home
        assert 'href="/api/v1/catalog/activities/?pageSize=50&amp;page=1"' in home
        tours = client.get('/tours').content.decode()
        assert 'href="/api/v1/tours/filter-options/"' in tours
        assert 'href="/api/v1/catalog/tours/?sort=popular&amp;pageSize=12"' in tours
        assert 'href="/api/v1/catalog/tours/' not in client.get('/tours?sort=newest').content.decode()
        assert 'href="/api/v1/catalog/destinations/?pageSize=50&amp;page=1"' in client.get('/destinations?region=NORTH').content.decode()
        assert client.get('/profile')['X-Robots-Tag'] == 'noindex,nofollow'
        assert client.get('/blog/missing').status_code == 404
        assert client.get('/api/v1/missing/').status_code == 404
        assert client.get('/assets/missing.js').status_code == 404
        assert client.post('/tours').status_code == 405
        with patch('apps.catalog.seo.metadata_for_path', side_effect=DatabaseError):
            failed = client.get('/')
        assert failed.status_code == 503 and failed['X-Robots-Tag'] == 'noindex,nofollow'
    index_document.cache_clear()


def test_only_fingerprinted_catalog_photos_are_cached_as_immutable():
    headers = {}
    asset_headers(headers, "", "/assets/dest-sontra-peninsula-640-DeAXgYcb.webp")
    assert "immutable" in headers["Cache-Control"]
    for url in ("/assets/hero-bg.jpg", "/assets/some-photo.webp", "/api/v1/catalog/images/abc/"):
        headers = {}
        asset_headers(headers, "", url)
        assert "Cache-Control" not in headers
