import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchActivities, fetchDestinations, fetchToursPage } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import TourCard from "../components/TourCard";

export default function Tours() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") || "";
  const destination = params.get("destination") || "";
  const activity = params.get("activity") || "";
  const fitnessLevel = params.get("fitnessLevel") || "";
  const sort = params.get("sort") || "popular";
  const page = Math.max(1, Number(params.get("page") || "1") || 1);

  const toursQuery = useQuery({
    queryKey: ["tours", { q, destination, activity, fitnessLevel, sort, page }],
    queryFn: ({ signal }) =>
      fetchToursPage({ q, destination, activity, fitnessLevel, sort, page, pageSize: 9 }, signal),
  });

  const destQuery = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
  });

  const actQuery = useQuery({
    queryKey: ["activities"],
    queryFn: ({ signal }) => fetchActivities(signal),
  });

  const updateFilter = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next);
  };

  const resetFilters = () => setParams({});

  return (
    <main className="content page">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Tour catalog</p>
          <h1>Chọn hành trình của bạn</h1>
        </div>
      </div>

      <form
        className="filter-panel"
        onSubmit={(event) => {
          event.preventDefault();
          const value = new FormData(event.currentTarget).get("q")?.toString() || "";
          updateFilter("q", value.trim());
        }}
      >
        <div className="filter-field">
          <label htmlFor="tour-search-input">Từ khóa tìm kiếm</label>
          <input id="tour-search-input" name="q" defaultValue={q} placeholder="Tìm tour, điểm đến…" />
        </div>
        <div className="filter-field">
          <label htmlFor="tour-dest-select">Điểm đến</label>
          <select id="tour-dest-select" value={destination} onChange={(e) => updateFilter("destination", e.target.value)}>
            <option value="">Tất cả điểm đến</option>
            {destQuery.data?.map((d) => (
              <option key={d.id} value={d.slug}>
                {d.name}
              </option>
            ))}
          </select>
        </div>
        <div className="filter-field">
          <label htmlFor="tour-activity-select">Hoạt động</label>
          <select id="tour-activity-select" value={activity} onChange={(e) => updateFilter("activity", e.target.value)}>
            <option value="">Tất cả hoạt động</option>
            {actQuery.data?.map((a) => (
              <option key={a.id} value={a.slug}>
                {a.name}
              </option>
            ))}
          </select>
        </div>
        <div className="filter-field">
          <label htmlFor="tour-fitness-select">Mức vận động</label>
          <select id="tour-fitness-select" value={fitnessLevel} onChange={(e) => updateFilter("fitnessLevel", e.target.value)}>
            <option value="">Mọi mức độ</option>
            <option value="EASY">Nhẹ nhàng (Easy)</option>
            <option value="MODERATE">Trung bình (Moderate)</option>
            <option value="CHALLENGING">Thử thách (Challenging)</option>
          </select>
        </div>
        <div className="filter-field">
          <label htmlFor="tour-sort-select">Sắp xếp</label>
          <select id="tour-sort-select" value={sort} onChange={(e) => updateFilter("sort", e.target.value)}>
            <option value="popular">Phổ biến nhất</option>
            <option value="price_asc">Giá thấp đến cao</option>
            <option value="price_desc">Giá cao đến thấp</option>
            <option value="rating_desc">Đánh giá cao nhất</option>
            <option value="newest">Mới nhất</option>
          </select>
        </div>
        <div className="filter-actions">
          <button className="primary-button" type="submit">
            Tìm kiếm
          </button>
          <button className="secondary-button" type="button" onClick={resetFilters}>
            Đặt lại
          </button>
        </div>
      </form>

      {toursQuery.isLoading && (
        <div className="state" aria-live="polite">
          Đang tải dữ liệu từ Django API…
        </div>
      )}
      <QueryState
        error={toursQuery.error as Error | null}
        empty={!toursQuery.isLoading && !toursQuery.error && toursQuery.data?.items.length === 0}
        onRetry={() => void toursQuery.refetch()}
        onReset={resetFilters}
      />
      {toursQuery.data && toursQuery.data.items.length > 0 && (
        <>
          <div className="tour-grid">
            {toursQuery.data.items.map((tour) => (
              <TourCard key={tour.id} tour={tour} />
            ))}
          </div>
          {toursQuery.data.meta.totalPages > 1 && (
            <nav className="pagination" aria-label="Phân trang danh sách tour">
              <button type="button" disabled={page <= 1} onClick={() => updateFilter("page", String(page - 1))}>
                ← Trang trước
              </button>
              <span>
                Trang {toursQuery.data.meta.page} / {toursQuery.data.meta.totalPages} ({toursQuery.data.meta.totalItems} tour)
              </span>
              <button
                type="button"
                disabled={page >= toursQuery.data.meta.totalPages}
                onClick={() => updateFilter("page", String(page + 1))}
              >
                Trang sau →
              </button>
            </nav>
          )}
        </>
      )}
    </main>
  );
}
