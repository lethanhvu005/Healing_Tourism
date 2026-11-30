import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchDestination } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import TourCard from "../components/TourCard";

export default function DestinationDetails() {
  const { slug = "" } = useParams();
  const query = useQuery({
    queryKey: ["destination", slug],
    queryFn: ({ signal }) => fetchDestination(slug, signal),
    enabled: Boolean(slug),
  });
  if (query.isLoading) {
    return (
      <main className="content page">
        <div className="state" aria-live="polite">
          Đang tải chi tiết điểm đến…
        </div>
      </main>
    );
  }
  if (query.error || !query.data) {
    return (
      <main className="content page">
        <QueryState error={query.error as Error | null} onRetry={() => void query.refetch()} />
      </main>
    );
  }
  const dest = query.data;
  const tours = dest.tours || [];
  return (
    <main className="content page detail">
      <Link to="/destinations">← Tất cả điểm đến</Link>
      <img className="detail-image" src={dest.heroImageUrl || "/assets/tea-hills-bg.jpg"} alt={dest.name} />
      <p className="eyebrow">
        {dest.province} {dest.isVerifiedSafe ? "· ĐÃ XÁC MINH AN TOÀN" : ""}
      </p>
      <h1>{dest.name}</h1>
      <p className="lead">{dest.description || dest.summary}</p>
      <section className="detail-section" aria-label="Các tour tại điểm đến">
        <h2>Hành trình tại {dest.name}</h2>
        {tours.length === 0 ? (
          <QueryState empty />
        ) : (
          <div className="tour-grid">
            {tours.map((tour) => (
              <TourCard key={tour.id} tour={tour} />
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
