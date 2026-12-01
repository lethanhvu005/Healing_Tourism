import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchTour, fetchDestination, fetchActivity } from '../services/api/catalogApi';

const titles: Record<string, string> = {
  '/': 'Hành trình chữa lành tự nhiên', '/explore': 'Khám phá những miền xanh', '/tours': 'Chọn hành trình của bạn',
  '/destinations': 'Điểm đến chữa lành', '/activities': 'Hoạt động và trải nghiệm', '/search': 'Tìm kiếm hành trình',
};

export default function PageMetadata() {
  const { pathname } = useLocation();
  const match = pathname.match(/^\/(tours|destinations|activities)\/([^/]+)\/?$/);
  const kind = match?.[1];
  const slug = match?.[2] || '';
  const tour = useQuery({ queryKey: ['tour', slug], queryFn: ({ signal }) => fetchTour(slug, signal), enabled: kind === 'tours' });
  const destination = useQuery({ queryKey: ['destination', slug], queryFn: ({ signal }) => fetchDestination(slug, signal), enabled: kind === 'destinations' });
  const activity = useQuery({ queryKey: ['activity', slug], queryFn: ({ signal }) => fetchActivity(slug, signal), enabled: kind === 'activities' });
  const query = kind === 'tours' ? tour : kind === 'destinations' ? destination : activity;
  const data = match ? query.data : undefined;
  const publicPage = Boolean(titles[pathname] || (match && data));
  const title = data ? ('title' in data ? data.title : data.name) : titles[pathname] || (match && query.isLoading ? 'Đang tải hành trình' : 'Healing Tourism');
  const description = data?.summary || 'Khám phá các hành trình thiên nhiên, lịch khởi hành và điều kiện tham gia tại Healing Tourism.';
  const image = kind === 'tours' ? tour.data?.coverImage?.url : kind === 'destinations' ? destination.data?.heroImageUrl : undefined;
  const origin = new URL(document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]')?.href || window.location.origin).origin;
  const canonical = new URL(pathname === '/' ? '/' : pathname.replace(/\/$/, ''), origin).href;

  useEffect(() => {
    document.title = `${title} | Healing Tourism`;
    function meta(key: string, value: string, property = false) {
      const attribute = property ? 'property' : 'name';
      let node = document.head.querySelector<HTMLMetaElement>(`meta[${attribute}="${key}"]`);
      if (!node) { node = document.createElement('meta'); node.setAttribute(attribute, key); document.head.append(node); }
      node.content = value;
    }
    meta('description', description);
    meta('robots', publicPage && pathname !== '/search' && !data?.isDemoData ? 'index,follow' : pathname === '/search' ? 'noindex,follow' : 'noindex,nofollow');
    meta('og:title', title, true); meta('og:description', description, true);
    meta('og:url', canonical, true); meta('og:type', 'website', true);
    if (image) meta('og:image', new URL(image, origin).href, true);
    else document.head.querySelector('meta[property="og:image"]')?.remove();
    let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
    if (!link) { link = document.createElement('link'); link.rel = 'canonical'; document.head.append(link); }
    link.href = canonical;
    document.getElementById('catalog-structured-data')?.remove();
    if (publicPage && pathname !== '/search' && !data?.isDemoData) {
      const structured: Record<string, unknown> = { '@context': 'https://schema.org', '@type': kind === 'tours' ? 'TouristTrip' : kind === 'destinations' ? 'TouristDestination' : pathname === '/' ? 'WebSite' : 'CollectionPage', name: title, description, url: canonical };
      if (image) structured.image = new URL(image, origin).href;
      if (kind === 'tours' && tour.data) {
        structured.provider = { '@type': 'Organization', name: tour.data.partner?.companyName };
        if (tour.data.nextOpenDeparture && tour.data.safetyRequirements?.verifiedOrganizer && !tour.data.safetyRequirements.weatherAlertActive) {
          structured.offers = { '@type': 'Offer', price: tour.data.basePriceVnd, priceCurrency: 'VND', url: canonical };
        }
      }
      const script = document.createElement('script'); script.type = 'application/ld+json'; script.id = 'catalog-structured-data';
      script.textContent = JSON.stringify(structured); document.head.append(script);
    }
  }, [title, description, image, canonical, origin, publicPage, pathname, data, kind, tour.data]);
  return null;
}
