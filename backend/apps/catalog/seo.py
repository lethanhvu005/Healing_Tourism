from xml.etree.ElementTree import Element, SubElement, tostring
from django.conf import settings
from django.http import HttpResponse
from django.http import JsonResponse
import re
from apps.catalog.discovery import public_tours
from apps.catalog.models import Destination, Activity


def robots(request):
    paths = ['/management', '/admin', '/partner', '/profile', '/login', '/register', '/forgot-password', '/reset-password', '/verify-email', '/favorites', '/checkout', '/payment', '/bookings', '/my-bookings', '/api/']
    body = 'User-agent: *\n' + ''.join(f'Disallow: {p}\n' for p in paths)
    return HttpResponse(body+f'Sitemap: {settings.PUBLIC_APP_URL}/sitemap.xml\n', content_type='text/plain')


def sitemap(request):
    root = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    paths = ['/', '/explore', '/tours', '/destinations', '/activities']
    paths += [f'/tours/{slug}' for slug in public_tours().filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += [f'/destinations/{slug}' for slug in Destination.objects.filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += [f'/activities/{slug}' for slug in Activity.objects.filter(is_demo_data=False).values_list('slug', flat=True)]
    for path in paths:
        SubElement(SubElement(root, 'url'), 'loc').text = settings.PUBLIC_APP_URL + path
    return HttpResponse(tostring(root, encoding='utf-8', xml_declaration=True), content_type='application/xml')


def metadata(request):
    """Public metadata for the HTML delivery layer; never includes private records."""
    path = request.GET.get('path', '/')[:1000].rstrip('/') or '/'
    origin = settings.PUBLIC_APP_URL.rstrip('/')
    titles = {'/': 'Hành trình chữa lành tự nhiên', '/explore': 'Khám phá những miền xanh', '/tours': 'Chọn hành trình của bạn',
        '/destinations': 'Điểm đến chữa lành', '/activities': 'Hoạt động và trải nghiệm', '/search': 'Tìm kiếm hành trình'}
    title = titles.get(path)
    description = 'Khám phá các hành trình thiên nhiên, lịch khởi hành và điều kiện tham gia tại Healing Tourism.'
    image = ''
    schema_type = 'WebSite' if path == '/' else 'CollectionPage'
    demo = False
    match = re.fullmatch(r'/(tours|destinations|activities)/([a-zA-Z0-9_-]+)', path)
    if match:
        kind, slug = match.groups()
        qs = public_tours() if kind == 'tours' else Destination.objects.all() if kind == 'destinations' else Activity.objects.all()
        if not settings.ALLOW_DEMO_DATA:
            qs = qs.filter(is_demo_data=False)
        obj = qs.filter(slug=slug).first()
        if obj:
            title = obj.title if kind == 'tours' else obj.name
            description = obj.summary
            demo = obj.is_demo_data
            if kind == 'tours':
                cover = obj.images.first()
                image = cover.image_url if cover else obj.destination.hero_image_url
                schema_type = 'TouristTrip'
            elif kind == 'destinations':
                image, schema_type = obj.hero_image_url, 'TouristDestination'
    indexed = bool(title and path != '/search' and not demo)
    canonical = origin + path
    from urllib.parse import urljoin
    image = urljoin(origin + '/', image) if image else ''
    schema = {'@context': 'https://schema.org', '@type': schema_type, 'name': title, 'description': description, 'url': canonical} if indexed else None
    if schema and image:
        schema['image'] = image
    # Unknown paths and missing public slugs return an actual 404 HTML response.
    private = re.match(r'^/(login|register|forgot-password|reset-password|verify-email|profile|favorites|checkout|payment|bookings|my-bookings|management|admin|partner)(/|$)', path)
    return JsonResponse({'title': (title or 'Không tìm thấy trang' if not private else 'Tài khoản') + ' | Healing Tourism',
        'description': description, 'canonical': canonical, 'image': image, 'schema': schema,
        'robots': 'index,follow' if indexed else 'noindex,follow' if path == '/search' else 'noindex,nofollow',
        'status': 200 if title or private else 404})
