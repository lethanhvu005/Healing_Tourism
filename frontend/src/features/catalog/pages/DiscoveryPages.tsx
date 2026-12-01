import { Link, useParams, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchActivities, fetchActivity, fetchDestinations } from '../../../services/api/catalogApi';
import QueryState from '../../../components/ui/QueryState';
import TourCard from '../components/TourCard';

export function ActivitiesPage() {
  const query = useQuery({ queryKey: ['activities'], queryFn: ({ signal }) => fetchActivities(signal) });
  return <main className="content page"><h1>Hoạt động và trải nghiệm</h1>
    {query.isLoading && <p role="status">Đang tải hoạt động…</p>}
    <QueryState error={query.error} empty={query.data?.length === 0} onRetry={() => void query.refetch()} />
    <div className="tour-grid">{query.data?.map(activity => <article className="detail-box" key={activity.id}>
      <h2><Link to={`/activities/${activity.slug}`}>{activity.name}</Link></h2><p>{activity.summary}</p>
    </article>)}</div></main>;
}

export function ActivityPage() {
  const { slug = '' } = useParams();
  const query = useQuery({ queryKey: ['activity', slug], queryFn: ({ signal }) => fetchActivity(slug, signal) });
  return <main className="content page"><Link to="/activities">← Tất cả hoạt động</Link>
    {query.isLoading && <p role="status">Đang tải trải nghiệm…</p>}<QueryState error={query.error} onRetry={() => void query.refetch()} />
    {query.data && <><h1>{query.data.name}</h1><p className="lead">{query.data.summary}</p>
      <section className="detail-meta-grid"><div className="detail-box"><h2>Thể lực và an toàn</h2><p>{query.data.safety_guidance || 'Xem điều kiện đã xác minh của từng tour trước khi đặt.'}</p></div>
        <div className="detail-box"><h2>Trang bị cần chuẩn bị</h2><p>{query.data.equipment_guidance || 'Thông tin trang bị cụ thể được ghi trong lịch trình tour.'}</p></div></section>
      <Link to={`/tours?activity=${encodeURIComponent(slug)}`}>Lọc lịch khởi hành, giá và điều kiện</Link>
      <QueryState empty={!query.data.tours?.length} /><div className="tour-grid">{query.data.tours?.map(tour => <TourCard key={tour.id} tour={tour} />)}</div>
    </>}</main>;
}

export function ExplorePage() {
  const [params, setParams] = useSearchParams();
  const query = useQuery({ queryKey: ['destinations'], queryFn: ({ signal }) => fetchDestinations(signal) });
  const allVerified = query.data?.filter(d => d.isVerifiedSafe && d.latitude != null && d.longitude != null) ?? [];
  const verified = allVerified.filter(d => (!params.get('region') || d.region === params.get('region')) && (!params.get('theme') || d.theme === params.get('theme')) && (!params.get('season') || d.best_season === params.get('season')));
  const update = (key: string, value: string) => { const next = new URLSearchParams(params); if (value) next.set(key, value); else next.delete(key); setParams(next); };
  return <main className="content page"><h1>Khám phá những miền xanh</h1><p className="lead">Chọn điểm đến đã xác minh và xem các hành trình đang được công bố.</p>
    <nav className="detail-actions" aria-label="Khám phá"><Link to="/destinations">Điểm đến</Link><Link to="/activities">Hoạt động</Link><Link to="/search">Tìm hành trình</Link></nav>
    <div className="filter-panel">{([['region', 'Vùng miền', 'region'], ['theme', 'Chủ đề', 'theme'], ['season', 'Mùa trải nghiệm', 'best_season']] as const).map(([key, label, field]) => <div className="filter-field" key={key}>
      <label htmlFor={`explore-${key}`}>{label}</label><select id={`explore-${key}`} value={params.get(key) || ''} onChange={e => update(key, e.target.value)}>
        <option value="">Tất cả</option>{[...new Set(allVerified.map(d => d[field]).filter(Boolean))].map(value => <option key={value} value={value}>{value}</option>)}
      </select></div>)}<button className="secondary-button" onClick={() => setParams({})}>Đặt lại bộ lọc</button></div>
    {query.isLoading && <p role="status">Đang tải bản đồ…</p>}<QueryState error={query.error} empty={Boolean(query.data) && !verified.length} onRetry={() => void query.refetch()} />
    {verified.length > 0 && <>
      <svg role="img" aria-label="Vị trí các điểm đến đã xác minh theo kinh độ và vĩ độ" viewBox="0 0 600 460" className="discovery-map">
        <rect width="600" height="460" rx="24" fill="#e2ecdf" />
        <text x="24" y="35" fill="#173c2b">Tọa độ điểm đến • chọn điểm để khám phá</text>
        {verified.map(d => { const x = 40 + (Number(d.longitude) - 100) * 45; const y = 420 - (Number(d.latitude) - 8) * 24; return <a key={d.id} href={`/destinations/${d.slug}`} aria-label={d.name}>
          <circle cx={Math.max(20, Math.min(580, x))} cy={Math.max(50, Math.min(420, y))} r="9" fill="#246b44"><title>{d.name}</title></circle>
        </a>; })}
      </svg>
      <div className="tour-grid">{verified.map(d => <article className="detail-box" key={d.id}><h2><Link to={`/destinations/${d.slug}`}>{d.name}</Link></h2><p>{d.region} · {d.province}</p><p>{d.summary}</p><p>Tọa độ: {d.latitude}, {d.longitude}</p></article>)}</div>
    </>}
  </main>;
}

export function NotFoundPage() {
  return <main className="content page"><p className="eyebrow">404</p><h1>Không tìm thấy trang</h1><p>Địa chỉ này không còn tồn tại hoặc chưa được mở.</p>
    <div className="detail-actions"><Link to="/">Trang chủ</Link><Link to="/search">Tìm hành trình</Link></div></main>;
}
