"""Fail-closed deployment inputs. Errors name keys, never secret values."""
import os
import re
from urllib.parse import urlsplit
from django.core.exceptions import ImproperlyConfigured


def required(name, *, secret=False, minimum=1):
    value = os.environ.get(name, '').strip()
    unsafe = ('change-me', 'replace', 'dev-only', 'sandbox-webhook', 'healing_dev', 'example', 'synthetic-test')
    if len(value) < minimum or (secret and (len(set(value)) < 8 or any(s in value.lower() for s in unsafe))):
        raise ImproperlyConfigured(f'{name} must be explicitly configured with a deployment value.')
    return value


def origin(name):
    value = required(name)
    parsed = urlsplit(value)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
        raise ImproperlyConfigured(f'{name} must be an HTTPS origin without credentials, path or query.')
    return value.rstrip('/')


def configuration():
    stage = required('DEPLOYMENT_STAGE')
    if stage not in ('staging', 'production'):
        raise ImproperlyConfigured('DEPLOYMENT_STAGE must be staging or production.')
    public_url = origin('PUBLIC_APP_URL')
    hosts = [h.strip() for h in required('DJANGO_ALLOWED_HOSTS').split(',') if h.strip()]
    if not hosts or any('*' in h or h.startswith('.') or '/' in h or ':' in h for h in hosts) or urlsplit(public_url).hostname not in hosts:
        raise ImproperlyConfigured('DJANGO_ALLOWED_HOSTS must list exact hostnames including PUBLIC_APP_URL.')
    # Render's public hostname is platform configuration, never a request header.
    # Keep the explicit canonical origin/hosts mandatory for custom domains.
    render_host = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '').strip().lower()
    if os.environ.get('RENDER') == 'true' and render_host:
        if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com', render_host):
            raise ImproperlyConfigured('RENDER_EXTERNAL_HOSTNAME must be an exact Render public hostname.')
        if render_host not in hosts:
            hosts.append(render_host)
    db = {key: required(name, secret=key == 'PASSWORD', minimum=16 if key == 'PASSWORD' else 1)
          for key, name in [('NAME', 'POSTGRES_DB'), ('USER', 'POSTGRES_USER'), ('PASSWORD', 'POSTGRES_PASSWORD'), ('HOST', 'POSTGRES_HOST')]}
    sslmode = required('POSTGRES_SSLMODE')
    if sslmode not in ('require', 'verify-full', 'disable'):
        raise ImproperlyConfigured('POSTGRES_SSLMODE must be require, verify-full or explicitly disable on a private network.')
    mode = required('PAYMENT_DEPLOYMENT_MODE')
    if mode not in ('disabled', 'vnpay_sandbox') or (mode == 'vnpay_sandbox' and stage != 'staging'):
        raise ImproperlyConfigured('Live payment is not implemented. Use disabled, or vnpay_sandbox only on staging.')
    payment = {'VNPAY_TMN_CODE': '', 'VNPAY_HASH_SECRET': '', 'VNPAY_RETURN_URL': ''}
    if mode == 'vnpay_sandbox':
        payment = {'VNPAY_TMN_CODE': required('VNPAY_TMN_CODE'),
                   'VNPAY_HASH_SECRET': required('VNPAY_HASH_SECRET', secret=True, minimum=32),
                   'VNPAY_RETURN_URL': required('VNPAY_RETURN_URL')}
        if payment['VNPAY_RETURN_URL'] != public_url + '/api/v1/payments/vnpay/return/':
            raise ImproperlyConfigured('VNPAY_RETURN_URL must use the same PUBLIC_APP_URL and callback path.')
    # File/console/locmem delivery is never accepted in deployment settings.
    email = {'EMAIL_HOST': required('EMAIL_HOST'), 'DEFAULT_FROM_EMAIL': required('DEFAULT_FROM_EMAIL')}
    if email['EMAIL_HOST'] in ('localhost', '127.0.0.1'):
        raise ImproperlyConfigured('EMAIL_HOST must be the explicitly provisioned SMTP service.')
    email['EMAIL_HOST_USER'] = required('EMAIL_HOST_USER')
    email['EMAIL_HOST_PASSWORD'] = required('EMAIL_HOST_PASSWORD', secret=True, minimum=16)
    return {'stage': stage, 'public_url': public_url, 'hosts': hosts, 'db': db, 'sslmode': sslmode,
            'secret': required('DJANGO_SECRET_KEY', secret=True, minimum=50), 'payment': payment, 'email': email}
