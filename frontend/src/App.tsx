import { Link, Route, Routes, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  fetchActivities,
  fetchDestination,
  fetchDestinations,
  fetchTour,
  fetchToursPage,
  type Tour,
} from "./catalogApi";
import { formatVnd } from "./lib/api";

function Header() {
  return (
    <header className="site-header">
      <Link className="brand" to="/">
        Healing <span>Tourism</span>
      </Link>
      <nav aria-label="Điều hướng chính">
        <Link to="/tours">Khám phá tour</Link>
        <Link to="/destinations">Điểm đến</Link>
        <a href="/admin/">Quản trị</a>
      </nav>
    </header>
  );
}

function QueryState({
  error,
  empty,
  onRetry,
  onReset,
}: {
  error?: Error | null;
  empty?: boolean;
  onRetry?: () => void;
  onReset?: () => void;
}) {
  if (error) {
    return (
      <div className="state error-state" role="alert" aria-live="polite">
        <strong>Không thể tải dữ liệu từ máy chủ</strong>
        <span>{error.message}</span>
        <button type="button" onClick={() => (onRetry ? onRetry() : window.location.reload())}>
          Thử lại
        </button>
      </div>
    );
  }
  if (empty) {
    return (
      <div className="state" aria-live="polite">
        <strong>Chưa có dữ liệu phù hợp</strong>
        <span>Hiện chưa có bản ghi nào khớp với tiêu chí tìm kiếm trong cơ sở dữ liệu.</span>
        {onReset && (
          <button type="button" onClick={onReset}>
            Đặt lại bộ lọc
          </button>
        )}
      </div>
    );
  }
  return null;
}

function TourCard({ tour }: { tour: Tour }) {
  const image = tour.coverImage?.url || tour.destination.heroImageUrl || "/assets/hero-bg.jpg";
  const hasReviews = (tour.verifiedReviewCount ?? 0) > 0;
  return (
    <Link className="tour-card" to={`/tours/${tour.slug}`}>
      <img src={image} alt={tour.coverImage?.altText || tour.title} width={640} height={420} loading="lazy" />
      <div className="tour-card-body">
        <p className="eyebrow">
          {tour.destination.name}
          {tour.isDemoData ? " · DEMO" : ""}
        </p>
        <h3>{tour.title}</h3>
        <p>{tour.summary}</p>
        <div className="tour-meta">
          <span>
            {tour.durationDays} ngày · {hasReviews ? `${tour.verifiedRatingAvg}★ (${tour.verifiedReviewCount})` : "Chưa có đánh giá"}
          </span>
          <strong>{formatVnd(tour.basePriceVnd)}</strong>
        </div>
      </div>
    </Link>
  );
}

function Home() {
  const query = useQuery({
    queryKey: ["tours", "featured"],
    queryFn: ({ signal }) => fetchToursPage({ pageSize: 6 }, signal),
  });
  return (
    <>
      <section className="hero">
        <div className="hero-overlay">
          <p className="eyebrow">EXPLORE · HEAL · DISCOVER</p>
          <h1>Hành trình chữa lành giữa thiên nhiên Việt Nam.</h1>
          <p>
            Khám phá các tour được xác minh an toàn, dữ liệu thật từ hệ thống và trải nghiệm được thiết kế có trách
            nhiệm.
          </p>
          <Link className="primary-button" to="/tours">
            Khám phá tour <span aria-hidden="true">↗</span>
          </Link>
        </div>
      </section>
      <main className="content">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Dữ liệu trực tiếp từ PostgreSQL</p>
            <h2>Hành trình nổi bật</h2>
          </div>
          <Link to="/tours">Xem tất cả →</Link>
        </div>
        {query.isLoading ? (
          <div className="state" aria-live="polite">
            Đang tải tour từ máy chủ…
          </div>
        ) : (
          <QueryState
            error={query.error as Error | null}
            empty={!query.error && query.data?.items.length === 0}
            onRetry={() => void query.refetch()}
          />
        )}
        {query.data && query.data.items.length > 0 && (
          <div className="tour-grid">
            {query.data.items.map((tour) => (
              <TourCard key={tour.id} tour={tour} />
            ))}
          </div>
        )}
      </main>
    </>
  );
}

function Tours() {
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
          <input
            id="tour-search-input"
            name="q"
            defaultValue={q}
            placeholder="Tìm tour, điểm đến…"
          />
        </div>
        <div className="filter-field">
          <label htmlFor="tour-dest-select">Điểm đến</label>
          <select
            id="tour-dest-select"
            value={destination}
            onChange={(e) => updateFilter("destination", e.target.value)}
          >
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
          <select
            id="tour-activity-select"
            value={activity}
            onChange={(e) => updateFilter("activity", e.target.value)}
          >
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
          <select
            id="tour-fitness-select"
            value={fitnessLevel}
            onChange={(e) => updateFilter("fitnessLevel", e.target.value)}
          >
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
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => updateFilter("page", String(page - 1))}
              >
                ← Trang trước
              </button>
              <span>
                Trang {toursQuery.data.meta.page} / {toursQuery.data.meta.totalPages} (
                {toursQuery.data.meta.totalItems} tour)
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

function TourDetails() {
  const { slug = "" } = useParams();
  const query = useQuery({
    queryKey: ["tour", slug],
    queryFn: ({ signal }) => fetchTour(slug, signal),
    enabled: Boolean(slug),
  });
  if (query.isLoading) {
    return (
      <main className="content page">
        <div className="state" aria-live="polite">
          Đang tải chi tiết tour…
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
  const tour = query.data;
  const hasReviews = (tour.verifiedReviewCount ?? 0) > 0;

  return (
    <main className="content page detail">
      <Link to="/tours">← Quay lại danh sách</Link>
      <img
        className="detail-image"
        src={tour.coverImage?.url || tour.destination.heroImageUrl || "/assets/hero-bg.jpg"}
        alt={tour.title}
      />
      <p className="eyebrow">
        {tour.destination.name}, {tour.destination.province}
        {tour.isDemoData ? " · DỮ LIỆU DEMO" : ""}
      </p>
      <h1>{tour.title}</h1>
      <p className="lead">{tour.description || tour.summary}</p>
      <div className="detail-price">
        <span>Giá từ</span>
        <strong>{formatVnd(tour.basePriceVnd)}</strong>
        <span>/ {tour.durationDays} ngày</span>
        <span>
          · {hasReviews ? `${tour.verifiedRatingAvg}★ (${tour.verifiedReviewCount} đánh giá)` : "Chưa có đánh giá"}
        </span>
      </div>
      {tour.nextOpenDeparture && (
        <div className="availability">
          Khởi hành gần nhất: {tour.nextOpenDeparture.startDate} · còn {tour.nextOpenDeparture.remainingSeats} chỗ
        </div>
      )}
      <section className="detail-meta-grid" aria-label="Thông tin an toàn và chính sách">
        <div className="detail-box">
          <h2>Điều kiện tham gia & An toàn</h2>
          <p>
            Độ tuổi phù hợp: {tour.min_age ?? 6} – {tour.max_age ?? 70} tuổi · Mức vận động:{" "}
            {tour.fitness_level || "EASY"}
          </p>
          {tour.safetyRequirement && (
            <p>
              Tỷ lệ giám sát: {tour.safetyRequirement.supervisorRatio || "1:8"} ·{" "}
              {tour.safetyRequirement.insuranceIncluded ? "Đã bao gồm bảo hiểm" : "Chưa kèm bảo hiểm"}
            </p>
          )}
        </div>
        {tour.cancellation_policy && (
          <div className="detail-box">
            <h2>Chính sách hủy & Thời tiết</h2>
            <p>{tour.cancellation_policy}</p>
            {tour.weather_policy && <p>{tour.weather_policy}</p>}
          </div>
        )}
      </section>
      {tour.itineraries && tour.itineraries.length > 0 && (
        <section className="detail-section" aria-label="Lịch trình chi tiết">
          <h2>Lịch trình chi tiết</h2>
          <div className="itinerary-list">
            {tour.itineraries.map((day) => (
              <article key={day.id} className="detail-box">
                <h3>
                  Ngày {day.dayNumber}: {day.title}
                </h3>
                <p>{day.description}</p>
              </article>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}

function Destinations() {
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
              <img
                src={destination.heroImageUrl || "/assets/tea-hills-bg.jpg"}
                alt={destination.name}
                width={640}
                height={420}
              />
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

function DestinationDetails() {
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

export default function App() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/tours" element={<Tours />} />
        <Route path="/tours/:slug" element={<TourDetails />} />
        <Route path="/destinations" element={<Destinations />} />
        <Route path="/destinations/:slug" element={<DestinationDetails />} />
        <Route path="*" element={<Home />} />
      </Routes>
      <footer>Healing Tourism · Dữ liệu tour được cung cấp bởi Django REST API và PostgreSQL.</footer>
    </>
  );
}
