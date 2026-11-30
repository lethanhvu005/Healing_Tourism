import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchDestinations } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";

export default function Destinations() {
  const query = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
  });
  return (
    <main className="content page">
      <p className="eyebrow">Explore Việt Nam</p>
      <h1>Điểm đến chữa lành</h1>
      {query.isLoading && (
        <div className="state" aria-live="polite">
          Đang tải điểm đến…
        </div>
      )}
      <QueryState
        error={query.error as Error | null}
        empty={!query.isLoading && !query.error && query.data?.length === 0}
        onRetry={() => void query.refetch()}
      />
      {query.data && query.data.length > 0 && (
        <div className="destination-grid">
          {query.data.map((destination) => (
            <Link className="destination-card" key={destination.id} to={`/destinations/${destination.slug}`}>
              <img src={destination.heroImageUrl || "/assets/tea-hills-bg.jpg"} alt={destination.name} width={640} height={420} />
              <div>
                <h2>{destination.name}</h2>
                <p>{destination.province}</p>
                <span>{destination.summary}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}
