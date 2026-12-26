"""Deliver the built React document with escaped, database-backed public metadata."""
import json
import re
from functools import lru_cache
from pathlib import Path
from django.conf import settings
from django.db import DatabaseError
from django.http import HttpResponse, HttpResponseNotAllowed
from django.utils.html import escape

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'self'; form-action 'self';")


def asset_headers(headers, path, url):
    headers['X-Content-Type-Options'] = 'nosniff'
    if re.fullmatch(r'/assets/[\w-]+-\d+-[\w-]{8}\.webp', url):
        # Only Vite's content-addressed derivatives are immutable.
        headers['Cache-Control'] = 'public, max-age=31536000, immutable'
    if url.endswith('.html'):
        headers['X-Robots-Tag'] = 'noindex,nofollow'
        headers['Cache-Control'] = 'no-store'
        headers['Content-Security-Policy'] = CSP


@lru_cache(maxsize=2)
def index_document(directory):
    return (Path(directory) / 'index.html').read_text(encoding='utf-8')


def frontend(request, path=''):
    from apps.catalog.seo import metadata_for_path
    if request.method not in ('GET', 'HEAD'):
        return HttpResponseNotAllowed(['GET', 'HEAD'])
    # Missing assets/API/admin endpoints must not become a successful SPA response.
    if path.split('/')[0] in ('api', 'admin', 'static', 'assets') or re.search(r'\.[^/]+$', path):
        return HttpResponse(status=404)
    html = index_document(str(settings.FRONTEND_DIST))
    try:
        data = metadata_for_path('/' + path)
    except DatabaseError:
        response = HttpResponse(html, status=503, content_type='text/html; charset=utf-8')
        response['X-Robots-Tag'] = 'noindex,nofollow'
    else:
        title, description, canonical = (escape(data[key]) for key in ('title', 'description', 'canonical'))
        head = (f'<title>{title}</title><meta name="description" content="{description}">'
                f'<meta name="robots" content="{escape(data["robots"])}"><link rel="canonical" href="{canonical}">'
                f'<meta property="og:title" content="{title}"><meta property="og:description" content="{description}">'
                f'<meta property="og:url" content="{canonical}"><meta property="og:type" content="website">')
        if data['image']:
            head += f'<meta property="og:image" content="{escape(data["image"])}">'
        if not path.strip('/'):
            head += ('<link rel="preload" as="fetch" crossorigin="use-credentials" '
                     'href="/api/v1/catalog/tours/?pageSize=6">'
                     '<link rel="preload" as="fetch" crossorigin="use-credentials" '
                     'href="/api/v1/catalog/activities/?pageSize=50&amp;page=1">')
        elif path.strip('/') == 'destinations':
            head += ('<link rel="preload" as="fetch" crossorigin="use-credentials" '
                     'href="/api/v1/catalog/destinations/?pageSize=50&amp;page=1">')
        elif path.strip('/') == 'tours':
            head += '<link rel="preload" as="fetch" crossorigin="use-credentials" href="/api/v1/tours/filter-options/">'
            if not request.GET:
                head += ('<link rel="preload" as="fetch" crossorigin="use-credentials" '
                         'href="/api/v1/catalog/tours/?sort=popular&amp;pageSize=12">')
        if data.get('heroImage'):
            head += f'<link rel="preload" as="image" fetchpriority="high" data-home-hero href="{escape(data["heroImage"])}">'
        if data['schema']:
            encoded = json.dumps(data['schema'], ensure_ascii=False).replace('<', '\\u003c')
            head += f'<script id="catalog-structured-data" type="application/ld+json">{encoded}</script>'
        html = re.sub(r'<title>[\s\S]*?</title>', '', html, flags=re.I)
        html = re.sub(r'<meta name="(?:description|robots)"[^>]*>', '', html)
        response = HttpResponse(html.replace('</head>', head + '</head>'), status=data['status'], content_type='text/html; charset=utf-8')
        response['X-Robots-Tag'] = data['robots']
    response['Cache-Control'] = 'private, no-store'
    response['Content-Security-Policy'] = CSP
    return response
