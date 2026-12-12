from xml.etree.ElementTree import Element, SubElement, tostring
from django.conf import settings
from django.http import HttpResponse
from django.http import JsonResponse
import re
from apps.catalog.discovery import public_tours
from apps.catalog.models import Destination, Activity
from apps.content.models import ContentEntry


def robots(request):
    paths = ['/management', '/admin', '/partner', '/profile', '/login', '/register', '/forgot-password', '/reset-password', '/verify-email', '/favorites', '/checkout', '/payment', '/bookings', '/my-bookings', '/support', '/inbox', '/newsletter', '/my-posts', '/saved-posts', '/guides/me', '/api/']
    body = 'User-agent: *\n' + ''.join(f'Disallow: {p}\n' for p in paths)
    return HttpResponse(body+f'Sitemap: {settings.PUBLIC_APP_URL}/sitemap.xml\n', content_type='text/plain')


def sitemap(request):
    from apps.partner.guide_services import public_guides_queryset

    root = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    paths = ['/', '/explore', '/tours', '/destinations', '/activities', '/guides', '/experiences']
    paths += [f'/tours/{slug}' for slug in public_tours().filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += [f'/destinations/{slug}' for slug in Destination.objects.filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += [f'/activities/{slug}' for slug in Activity.objects.filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += [f'/guides/{slug}' for slug in public_guides_queryset().filter(is_demo_data=False).values_list('slug', flat=True)]
    paths += ['/blog']
    paths += [f'/blog/{slug}' for slug in ContentEntry.objects.filter(kind='POST', status='PUBLISHED').values_list('slug', flat=True)]
    paths += [f'/{slug}' for slug in ContentEntry.objects.filter(kind='PAGE', status='PUBLISHED', slug__in=['about', 'contact', 'faq', 'policies']).values_list('slug', flat=True)]
    for path in paths:
        SubElement(SubElement(root, 'url'), 'loc').text = settings.PUBLIC_APP_URL + path
    return HttpResponse(tostring(root, encoding='utf-8', xml_declaration=True), content_type='application/xml')


def metadata(request):
    """Public metadata for the HTML delivery layer; never includes private records."""
    return JsonResponse(metadata_for_path(request.GET.get('path', '/')))


def metadata_for_path(path):
    path = path[:1000].rstrip('/') or '/'
    origin = settings.PUBLIC_APP_URL.rstrip('/')
    titles = {'/': 'Hành trình chữa lành tự nhiên', '/explore': 'Khám phá những miền xanh', '/tours': 'Chọn hành trình của bạn',
        '/destinations': 'Điểm đến chữa lành', '/activities': 'Hoạt động và trải nghiệm', '/search': 'Tìm kiếm hành trình', '/guides': 'Hướng dẫn viên đồng hành', '/experiences': 'Cộng đồng trải nghiệm'}
    title = titles.get(path)
    description = 'Khám phá các hành trình thiên nhiên, lịch khởi hành và điều kiện tham gia tại Healing Tourism.'
    image = ''
    schema_type = 'WebSite' if path == '/' else 'CollectionPage'
    demo = False
    hero_image = ''
    if path == '/':
        from django.db.models import Subquery
        from apps.catalog.discovery import search_tours
        from apps.catalog.models import TourImage
        first_tour = search_tours({}).values('pk')[:1]
        hero_image = TourImage.objects.filter(tour_id=Subquery(first_tour)).order_by(
            '-is_cover', 'sort_order', 'pk').values_list('image_url', flat=True).first() or ''
        # Never preload an untrusted/external URL from content fields.
        if not (re.fullmatch(r'/api/v1/catalog/images/[a-fA-F0-9-]+/', hero_image)
                or re.fullmatch(r'/assets/[a-zA-Z0-9_./-]+', hero_image)):
            hero_image = ''
    if path == '/blog':
        title = 'Cẩm nang hành trình'
    cms_page = path in ('/about', '/contact', '/faq', '/policies')
    cms_post = re.fullmatch(r'/blog/([a-zA-Z0-9_-]+)', path)
    if cms_page or cms_post or path == '/':
        slug = path.lstrip('/') if cms_page else cms_post.group(1) if cms_post else 'home-hero'
        entry = ContentEntry.objects.filter(slug=slug, status='PUBLISHED', kind='PAGE' if cms_page else 'POST' if cms_post else 'CONFIG').first()
        if entry:
            title = entry.seo_title or entry.title
            description = entry.seo_description or entry.summary
            image = f'/api/v1/content/assets/{entry.image_id}/' if entry.image_id else ''
            schema_type = 'Article' if cms_post else 'WebPage'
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
    guide_match = re.fullmatch(r'/guides/([a-zA-Z0-9_-]+)', path)
    if guide_match and guide_match.group(1) != 'me':
        from apps.partner.guide_services import public_guides_queryset
        guide = public_guides_queryset().filter(slug=guide_match.group(1)).first()
        if guide:
            title, description, image = guide.full_name, guide.short_bio, guide.cover_image_url or guide.avatar_url
            demo, schema_type = guide.is_demo_data, 'ProfilePage'
    indexed = bool(title and path != '/search' and not demo)
    canonical = origin + path
    from urllib.parse import urljoin
    image = urljoin(origin + '/', image) if image else ''
    schema = {'@context': 'https://schema.org', '@type': schema_type, 'name': title, 'description': description, 'url': canonical} if indexed else None
    if schema and image:
        schema['image'] = image
    # Unknown paths and missing public slugs return an actual 404 HTML response.
    private = re.match(r'^/(login|register|forgot-password|reset-password|verify-email|profile|favorites|checkout|payment|bookings|my-bookings|management|admin|partner|support|inbox|newsletter|my-posts|saved-posts|guides/me)(/|$)', path)
    return {'heroImage': hero_image, 'title': (title or 'Không tìm thấy trang' if not private else 'Tài khoản') + ' | Healing Tourism',
        'description': description, 'canonical': canonical, 'image': image, 'schema': schema,
        'robots': 'index,follow' if indexed else 'noindex,follow' if path == '/search' else 'noindex,nofollow',
        'status': 200 if title or private or cms_page else 404}
