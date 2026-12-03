"""Bounded process/thread budget; no query strings, tokens or PII in access logs."""
import os

bind = '0.0.0.0:8000'
workers = int(os.environ.get('WEB_CONCURRENCY', '2'))
threads = int(os.environ.get('WEB_THREADS', '2'))
worker_class = 'gthread'
timeout = 30
graceful_timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
accesslog = None
errorlog = '-'
capture_output = True
# Django trusts X-Forwarded-Proto only with explicit opt-in; the TLS ingress
# must replace this header and the application socket must remain private.
forwarded_allow_ips = ''
