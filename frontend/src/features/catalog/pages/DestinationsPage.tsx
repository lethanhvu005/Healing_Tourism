import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchDestinations } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";

export default function Destinations() {
  const [params, setParams] = useSearchParams();
  const query = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
  });
  const region = params.get('region') || '';
  const destinations = query.data?.filter(d => !region || d.region === region);
  return (
    <main className="content page">
      <p className="eyebrow">Explore Việt Nam</p>
      <h1>Điểm đến chữa lành</h1>
      <div className="filter-panel"><div className="filter-field"><label htmlFor="destination-region">Vùng miền</label>
        <select id="destination-region" value={region} onChange={e => setParams(e.target.value ? { region: e.target.value } : {})}>
          <option value="">Tất cả vùng miền</option>{[...new Set(query.data?.map(d => d.region).filter(Boolean))].map(r => <option key={r} value={r}>{r}</option>)}
        </select></div></div>
      {query.isLoading && (
        <div className="state" aria-live="polite">
          Đang tải điểm đến…
        </div>
      )}
      <QueryState
        error={query.error as Error | null}
        empty={!query.isLoading && !query.error && destinations?.length === 0}
        onRetry={() => void query.refetch()}
      />
      {query.data && query.data.length > 0 && (
        <div className="destination-grid">
          {destinations?.map((destination) => (
            <Link className="destination-card" key={destination.id} to={`/destinations/${destination.slug}`}>
              <img src={destination.heroImageUrl || "/assets/tea-hills-bg.jpg"} alt={destination.name} width={640} height={420} />
              <div>
                <h2>{destination.name}</h2>
                <p>{destination.province}</p>
                <p>{destination.openTourCount ?? 0} hành trình có lịch còn chỗ</p>
                <span>{destination.summary}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}
