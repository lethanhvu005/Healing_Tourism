import { Navigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchFavorites, fetchMe, removeFavorite } from "../../../services/api/authBookingApi";
import QueryState from "../../../components/ui/QueryState";
import TourCard from "../../catalog/components/TourCard";

export default function FavoritesPage() {
  const qc = useQueryClient();
  const meQuery = useQuery({ queryKey: ["auth", "me"], queryFn: fetchMe, retry: false });
  const favQuery = useQuery({ queryKey: ["favorites"], queryFn: fetchFavorites, enabled: Boolean(meQuery.data) });
  const rmMut = useMutation({
    mutationFn: (id: string) => removeFavorite(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["favorites"] }),
  });

  if (!meQuery.isLoading && !meQuery.data) return <Navigate to="/login" replace />;

  return (
    <main className="content page">
      <h1>Tour yêu thích</h1>
      {favQuery.isLoading && <div className="state">Đang tải danh sách yêu thích…</div>}
      <QueryState
        error={favQuery.error as Error | null}
        empty={!favQuery.isLoading && !favQuery.error && favQuery.data?.length === 0}
        onRetry={() => void favQuery.refetch()}
      />
      {favQuery.data && favQuery.data.length > 0 && (
        <div className="tour-grid">
          {favQuery.data.map((tour) => (
            <div key={tour.id} className="detail-box">
              <TourCard tour={tour} />
              <button type="button" className="secondary-button" onClick={() => rmMut.mutate(tour.id)}>
                Bỏ thích
              </button>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
