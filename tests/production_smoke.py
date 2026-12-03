"""Exercise a built deployment image in disposable Docker containers only.

Creates its own PostgreSQL database/network, uses synthetic rows and destroys
only containers it created. Never connects to the development/production DB.
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid


FIXTURE = '''
from datetime import timedelta
from django.utils import timezone
from apps.identity.models import User, AuditLog
from apps.partner.models import Partner
from apps.catalog.models import Tour, Destination
from apps.inventory.models import TourDeparture, InventoryHold
from apps.booking.models import Booking
from apps.payment.models import Payment, Refund, NotificationOutbox
from apps.content.models import ContentAsset, ContentEntry
u=User.objects.create_user(email='restore-customer@example.test')
p=Partner.objects.create(user=User.objects.create_user(email='restore-partner@example.test',role='PARTNER'),company_name='Synthetic restore operator',tax_code='RESTORE-TEST')
d=Destination.objects.create(name='Synthetic restore site',slug='restore-site',province='Test')
t=Tour.objects.create(partner=p,destination=d,title='Synthetic restore draft',slug='restore-tour',base_price_vnd=1000000,status='DRAFT')
departure=TourDeparture.objects.create(tour=t,start_date=timezone.localdate()+timedelta(days=20),end_date=timezone.localdate()+timedelta(days=21),max_capacity=10,confirmed_seats=1)
h=InventoryHold.objects.create(user=u,departure=departure,seats=1,status='CONVERTED',expires_at=timezone.now()+timedelta(minutes=10),idempotency_key='restore-hold',request_fingerprint='a'*64)
b=Booking.objects.create(user=u,departure=departure,hold=h,booking_code='RESTORE-ONLY',status='CONFIRMED',total_amount_vnd=1000000,final_amount_vnd=1000000,price_snapshot_jsonb={'total':1000000},policy_snapshot_jsonb={'fixture':'restore'})
payment=Payment.objects.create(booking=b,provider='INTERNAL_TEST',payment_code='restore-payment',status='SUCCEEDED',amount_due_vnd=1000000,amount_paid_vnd=1000000)
Refund.objects.create(booking=b,payment=payment,amount_vnd=250000,status='REQUESTED',reason='Synthetic restore request')
AuditLog.objects.create(actor=u,action='RESTORE_FIXTURE',target_type='Booking',target_id=str(b.pk))
NotificationOutbox.objects.create(dedup_key='restore-notification',recipient_user=u,event_type='RESTORE_FIXTURE')
asset=ContentAsset.objects.create(label='Synthetic bytes',data=b'restore-bytes',content_type='image/png',sha256='0'*64)
ContentEntry.objects.create(kind='POST',slug='restore-post',title='Synthetic restore story',status='PUBLISHED',image=asset)
print('Synthetic financial, inventory, audit and binary rows created')
'''

SNAPSHOT = """SELECT json_build_object(
 'bookings', (SELECT json_agg(row_to_json(b) ORDER BY b.id) FROM bookings b),
 'payments', (SELECT json_agg(row_to_json(p) ORDER BY p.id) FROM payments p),
 'refunds', (SELECT json_agg(row_to_json(r) ORDER BY r.id) FROM refunds r),
 'inventory', (SELECT json_agg(row_to_json(d) ORDER BY d.id) FROM tour_departures d),
 'holds', (SELECT json_agg(row_to_json(h) ORDER BY h.id) FROM inventory_holds h),
 'audit', (SELECT json_agg(row_to_json(a) ORDER BY a.id) FROM audit_logs a),
 'outbox', (SELECT json_agg(row_to_json(n) ORDER BY n.id) FROM notification_outbox n),
 'assets', (SELECT json_agg(json_build_object('id',id,'bytes',encode(data,'hex')) ORDER BY id) FROM content_contentasset));"""


def docker(*args, check=True):
    result = subprocess.run(['docker', *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if check and result.returncode:
        raise RuntimeError(f'Docker {args[0]} failed: {result.stderr[-2000:]}')
    return result


def eventually(check, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.5)  # bounded service readiness polling, not UI synchronization
    raise RuntimeError('Disposable service did not become ready')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main(image, staging_bootstrap=False):
    suffix = uuid.uuid4().hex[:10]
    network, database, web = (f'ht-smoke-{suffix}-{kind}' for kind in ('net', 'db', 'web'))
    env = {'DJANGO_SETTINGS_MODULE': 'config.settings.prod', 'DEPLOYMENT_STAGE': 'production',
           'DJANGO_SECRET_KEY': secrets.token_urlsafe(48), 'DJANGO_ALLOWED_HOSTS': 'localhost', 'PUBLIC_APP_URL': 'https://localhost',
           'POSTGRES_DB': 'app', 'POSTGRES_USER': 'app', 'POSTGRES_PASSWORD': secrets.token_urlsafe(24),
           'POSTGRES_HOST': database, 'POSTGRES_PORT': '5432', 'POSTGRES_SSLMODE': 'disable',
           'TRUST_PROXY_HEADERS': 'true', 'PAYMENT_DEPLOYMENT_MODE': 'disabled',
           'EMAIL_HOST': 'smtp.invalid', 'EMAIL_HOST_USER': 'smoke', 'EMAIL_HOST_PASSWORD': secrets.token_urlsafe(24),
           'DEFAULT_FROM_EMAIL': 'smoke@example.test', 'WEB_CONCURRENCY': '1', 'WEB_THREADS': '2'}
    if staging_bootstrap:
        env['DEPLOYMENT_STAGE'] = 'staging'
    fd, env_name = tempfile.mkstemp(prefix='ht-smoke-', suffix='.env')
    with os.fdopen(fd, 'w', encoding='utf-8') as file:
        file.write('\n'.join(f'{key}={value}' for key, value in env.items()))
    created = []
    try:
        docker('network', 'create', network)
        docker('run', '-d', '--name', database, '--network', network, '--env-file', env_name, 'postgres:16-alpine')
        created.append(database)
        eventually(lambda: docker('exec', database, 'pg_isready', '-U', 'app', '-d', 'app', check=False).returncode == 0)
        common = ['run', '--rm', '--network', network, '--env-file', env_name, image, 'python', 'manage.py']
        docker(*common, 'check', '--deploy', '--fail-level', 'WARNING')
        if not staging_bootstrap:
            docker(*common, 'migrate', '--noinput')
        command = ['python', 'start_staging.py'] if staging_bootstrap else []
        docker('run', '-d', '--name', web, '--network', network, '--env-file', env_name, '--read-only', '--tmpfs', '/tmp',
               '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true', '-p', '127.0.0.1::8000', image, *command)
        created.append(web)
        port = docker('port', web, '8000/tcp').stdout.strip().rsplit(':', 1)[1]
        opener = urllib.request.build_opener(NoRedirect, urllib.request.ProxyHandler({}))
        def get(path, forwarded=True):
            headers = {'Host': 'localhost'}
            if forwarded:
                headers['X-Forwarded-Proto'] = 'https'
            req = urllib.request.Request(f'http://127.0.0.1:{port}{path}', headers=headers)
            try:
                response = opener.open(req, timeout=5)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                return response.status, response.headers, response.read()
        eventually(lambda: get('/api/v1/ready/')[0] == 200)
        docker(*common, 'migrate', '--check')
        docker(*common, 'shell', '-c', FIXTURE)
        print('PASS: deployment checks and ' + ('single-instance staging bootstrap' if staging_bootstrap else 'release migrations'), flush=True)
        status, headers, html = get('/')
        assert status == 200 and b'<div id="root">' in html
        assert 'no-store' in headers['Cache-Control'] and 'script-src' in headers['Content-Security-Policy']
        assert get('/', forwarded=False)[0] == 301
        assert 'Strict-Transport-Security' in headers
        scripts = re.findall(rb'src="(/assets/[^\"]+\.js)"', html)
        assert scripts and get(scripts[0].decode())[0] == 200
        assert get('/static/admin/css/base.css')[0] == 200
        assert get('/api/v1/auth/csrf/')[1]['Set-Cookie'].find('Secure') >= 0
        assert get('/profile')[1]['X-Robots-Tag'] == 'noindex,nofollow'
        assert get('/blog/restore-post')[0] == 200 and b'Synthetic restore story' in get('/blog/restore-post')[2]
        assert get('/blog/missing')[0] == get('/assets/missing.js')[0] == 404
        assert docker('exec', web, 'id', '-u').stdout.strip() != '0'
        print('PASS: non-root read-only Gunicorn, static assets/admin CSS, HTTPS proxy, secure cookie, CSP, DB metadata and 404', flush=True)

        def snapshot(db):
            return json.loads(docker('exec', database, 'psql', '-U', 'app', '-d', db, '-At', '-c', SNAPSHOT).stdout)
        before = snapshot('app')
        assert all(before.values()), 'Restore evidence must include non-empty domain records'
        start = time.monotonic()
        docker('exec', database, 'pg_dump', '-U', 'app', '-d', 'app', '-Fc', '-f', '/tmp/smoke.dump')
        dump_seconds = time.monotonic() - start
        start = time.monotonic()
        docker('exec', database, 'createdb', '-U', 'app', 'restore_probe')  # refuses existing DB, no overwrite
        docker('exec', database, 'pg_restore', '-U', 'app', '--exit-on-error', '--no-owner', '--no-acl', '-d', 'restore_probe', '/tmp/smoke.dump')
        assert snapshot('restore_probe') == before
        restore_seconds = time.monotonic() - start
        print(json.dumps({'restore': 'PASS', 'dumpSeconds': round(dump_seconds, 2), 'restoreAndCompareSeconds': round(restore_seconds, 2),
                          'scope': 'isolated synthetic DB; no production RPO/RTO claim', 'domainsCompared': list(before)}), flush=True)
        docker('stop', database)
        assert get('/api/v1/ready/')[0] == 503 and get('/api/v1/health/')[0] == 200
        assert get('/')[0] == 503
        print('PASS: DB failure changes readiness/HTML to 503 while liveness remains 200', flush=True)
    except Exception:
        if web in created:
            diagnostic = docker('logs', '--tail', '45', web, check=False).stderr
            for key, value in env.items():
                if 'SECRET' in key or 'PASSWORD' in key:
                    diagnostic = diagnostic.replace(value, '[redacted]')
            print(diagnostic, flush=True)
        raise
    finally:
        for container in reversed(created):
            docker('rm', '-f', container, check=False)
        docker('network', 'rm', network, check=False)
        Path(env_name).unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', required=True)
    parser.add_argument('--staging-bootstrap', action='store_true')
    args = parser.parse_args()
    main(args.image, args.staging_bootstrap)
