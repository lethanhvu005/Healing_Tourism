import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { SlidersHorizontal, X } from "lucide-react";
import {
  fetchTourFilterOptions,
  fetchToursPage,
  type TourQueryParams,
} from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import TourCard from "../components/TourCard";
import "../styles/tours-filter.css";

const DEFAULT_PRICE_RANGES = [
  { key: "under_500k", label: "Dưới 500k", minPriceVnd: null, maxPriceVnd: 500000 },
  { key: "500k_1m", label: "500k – 1 triệu", minPriceVnd: 500000, maxPriceVnd: 1000000 },
  { key: "1m_2m", label: "1 – 2 triệu", minPriceVnd: 1000000, maxPriceVnd: 2000000 },
  { key: "2m_5m", label: "2 – 5 triệu", minPriceVnd: 2000000, maxPriceVnd: 5000000 },
  { key: "over_5m", label: "Trên 5 triệu", minPriceVnd: 5000000, maxPriceVnd: null },
];

const DEFAULT_DURATION_OPTIONS = [
  { key: "day_trip", label: "Trong ngày" },
  { key: "2d1n", label: "2 ngày 1 đêm" },
  { key: "3d2n", label: "3 ngày 2 đêm" },
  { key: "4plus", label: "Từ 4 ngày trở lên" },
];

const DEFAULT_FITNESS_LEVELS = [
  { value: "EASY", label: "Nhẹ nhàng" },
  { value: "MODERATE", label: "Trung bình" },
  { value: "CHALLENGING", label: "Thử thách" },
];

const GUEST_PRESETS = [
  { value: "1", label: "1 người" },
  { value: "2", label: "2 người" },
  { value: "4", label: "4 người" },
  { value: "6", label: "6+ người" },
];

const RATING_PRESETS = [
  { value: "3", label: "Từ 3★" },
  { value: "4", label: "Từ 4★" },
  { value: "4.5", label: "Từ 4.5★" },
];

function splitCsv(value: string): string[] {
  return value
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function Tours({ searchPage = false }: { searchPage?: boolean }) {
  const [params, setParams] = useSearchParams();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const rawPageSize = Number(params.get("pageSize"));
  const pageSize = Number.isInteger(rawPageSize) && rawPageSize >= 1 && rawPageSize <= 24 ? rawPageSize : 12;
  const q = params.get("q") || "";
  const destination = params.get("destination") || "";
  const province = params.get("province") || "";
  const departureCity = params.get("departureCity") || "";
  const activity = params.get("activity") || "";
  const fitnessLevel = params.get("fitnessLevel") || params.get("fitness") || "";
  const minPriceVnd = params.get("minPriceVnd") || params.get("minPrice") || "";
  const maxPriceVnd = params.get("maxPriceVnd") || params.get("maxPrice") || "";
  const durationBucket = params.get("durationBucket") || "";
  const date = params.get("date") || "";
  const minSeats = params.get("minSeats") || "";
  const age = params.get("age") || "";
  const rating = params.get("rating") || "";
  const availableOnly = params.get("availableOnly") || "";
  const guide = params.get("guide") || "";
  const featured = params.get("featured") || "";
  const sort = params.get("sort") || "popular";
  const page = Math.max(1, Number(params.get("page") || "1") || 1);
  const listView = params.get("view") === "list";

  const filters: TourQueryParams = {
    q,
    destination,
    province,
    departureCity,
    activity,
    fitnessLevel,
    minPriceVnd,
    maxPriceVnd,
    durationBucket,
    date,
    minSeats,
    age,
    rating,
    availableOnly,
    guide,
    featured,
    sort,
    page,
    pageSize,
  };

  const optionsQuery = useQuery({
    queryKey: ["tour-filter-options"],
    queryFn: ({ signal }) => fetchTourFilterOptions(signal),
    staleTime: 60_000,
  });

  const toursQuery = useQuery({
    queryKey: ["tours", filters],
    queryFn: ({ signal }) => fetchToursPage(filters, signal),
  });

  useEffect(() => {
    if (!drawerOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  const setSingleParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (key === "fitnessLevel") next.delete("fitness");
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next);
  };

  const toggleMultiParam = (key: string, item: string) => {
    const current = splitCsv(params.get(key) || "");
    const exists = current.includes(item);
    const updated = exists ? current.filter((v) => v !== item) : [...current, item];
    setSingleParam(key, updated.join(","));
  };

  const selectPriceRange = (minVal?: number | null, maxVal?: number | null) => {
    const next = new URLSearchParams(params);
    next.delete("minPrice");
    next.delete("maxPrice");
    const isSame =
      String(minVal ?? "") === minPriceVnd && String(maxVal ?? "") === maxPriceVnd;
    if (isSame) {
      next.delete("minPriceVnd");
      next.delete("maxPriceVnd");
    } else {
      if (minVal != null) next.set("minPriceVnd", String(minVal));
      else next.delete("minPriceVnd");
      if (maxVal != null) next.set("maxPriceVnd", String(maxVal));
      else next.delete("maxPriceVnd");
    }
    next.delete("page");
    setParams(next);
  };

  const resetFilters = () => setParams({});

  const opts = optionsQuery.data;
  const priceRanges = opts?.priceRanges?.length ? opts.priceRanges : DEFAULT_PRICE_RANGES;
  const durationOptions = opts?.durationOptions?.length ? opts.durationOptions : DEFAULT_DURATION_OPTIONS;
  const fitnessLevels = opts?.fitnessLevels?.length ? opts.fitnessLevels : DEFAULT_FITNESS_LEVELS;

  const selectedProvinces = splitCsv(province);
  const selectedDestinations = splitCsv(destination);
  const selectedDepartureCities = splitCsv(departureCity);
  const selectedActivities = splitCsv(activity);
  const selectedFitness = splitCsv(fitnessLevel);

  // Build active filter chips
  type Chip = { id: string; label: string; onRemove: () => void };
  const chips: Chip[] = [];

  if (q) {
    chips.push({ id: "q", label: `Từ khóa: ${q}`, onRemove: () => setSingleParam("q", "") });
  }
  for (const prov of selectedProvinces) {
    chips.push({
      id: `province-${prov}`,
      label: `Tỉnh: ${prov}`,
      onRemove: () => toggleMultiParam("province", prov),
    });
  }
  for (const destSlug of selectedDestinations) {
    const name = opts?.destinations.find((d) => d.slug === destSlug)?.name || destSlug;
    chips.push({
      id: `dest-${destSlug}`,
      label: `Điểm đến: ${name}`,
      onRemove: () => toggleMultiParam("destination", destSlug),
    });
  }
  for (const city of selectedDepartureCities) {
    chips.push({
      id: `depcity-${city}`,
      label: `Khởi hành: ${city}`,
      onRemove: () => toggleMultiParam("departureCity", city),
    });
  }
  for (const actSlug of selectedActivities) {
    const name = opts?.activities.find((a) => a.slug === actSlug)?.name || actSlug;
    chips.push({
      id: `act-${actSlug}`,
      label: `Hoạt động: ${name}`,
      onRemove: () => toggleMultiParam("activity", actSlug),
    });
  }
  for (const fit of selectedFitness) {
    const label = fitnessLevels.find((f) => f.value === fit)?.label || fit;
    chips.push({
      id: `fit-${fit}`,
      label: `Độ khó: ${label}`,
      onRemove: () => toggleMultiParam("fitnessLevel", fit),
    });
  }
  if (minPriceVnd || maxPriceVnd) {
    const matched = priceRanges.find(
      (r) => String(r.minPriceVnd ?? "") === minPriceVnd && String(r.maxPriceVnd ?? "") === maxPriceVnd,
    );
    chips.push({
      id: "price",
      label: `Giá: ${matched ? matched.label : `${minPriceVnd || "0"} – ${maxPriceVnd || "∞"} VND`}`,
      onRemove: () => {
        const next = new URLSearchParams(params);
        next.delete("minPriceVnd");
        next.delete("maxPriceVnd");
        next.delete("page");
        setParams(next);
      },
    });
  }
  if (durationBucket) {
    const label = durationOptions.find((d) => d.key === durationBucket)?.label || durationBucket;
    chips.push({
      id: "duration",
      label: `Thời gian: ${label}`,
      onRemove: () => setSingleParam("durationBucket", ""),
    });
  }
  if (date) {
    chips.push({ id: "date", label: `Ngày: ${date}`, onRemove: () => setSingleParam("date", "") });
  }
  if (minSeats) {
    chips.push({ id: "seats", label: `Số người: ${minSeats}+`, onRemove: () => setSingleParam("minSeats", "") });
  }
  if (age) {
    chips.push({ id: "age", label: `Độ tuổi: ${age}`, onRemove: () => setSingleParam("age", "") });
  }
  if (rating) {
    chips.push({ id: "rating", label: `Đánh giá: ≥ ${rating}★`, onRemove: () => setSingleParam("rating", "") });
  }
  if (availableOnly === "true") {
    chips.push({
      id: "availableOnly",
      label: "Chỉ tour còn chỗ",
      onRemove: () => setSingleParam("availableOnly", ""),
    });
  }
  if (guide) {
    const gName = opts?.guides.find((g) => g.slug === guide || g.id === guide)?.fullName || guide;
    chips.push({ id: "guide", label: `HDV: ${gName}`, onRemove: () => setSingleParam("guide", "") });
  }
  if (featured === "true") {
    chips.push({ id: "featured", label: "Tour nổi bật", onRemove: () => setSingleParam("featured", "") });
  }

  return (
    <main className="content page">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Khám phá tour chữa lành</p>
          <h1>{searchPage ? "Tìm kiếm hành trình" : "Chọn hành trình của bạn"}</h1>
        </div>
      </div>

      <div
        className={`tours-drawer-backdrop ${drawerOpen ? "is-open" : ""}`}
        onClick={() => setDrawerOpen(false)}
        aria-hidden="true"
      />

      <div className="tours-layout">
        {/* LEFT STICKY SIDEBAR / MOBILE DRAWER */}
        <aside
          id="tours-filter-sidebar"
          className={`tours-sidebar ${drawerOpen ? "is-drawer-open" : ""}`}
          aria-label="Bộ lọc tour"
        >
          <div className="tours-sidebar-header">
            <h2>Bộ lọc hành trình</h2>
            <button
              type="button"
              className="tours-sidebar-close"
              onClick={() => setDrawerOpen(false)}
              aria-label="Đóng bộ lọc"
            >
              Đóng ✕
            </button>
          </div>

          {/* 1. Địa điểm */}
          <section className="filter-section" aria-label="Lọc theo địa điểm">
            <h3 className="filter-section-title">Địa điểm</h3>

            {opts && opts.provinces.length > 0 && (
              <div style={{ marginBottom: "0.75rem" }}>
                <p style={{ margin: "0 0 0.35rem", fontSize: "0.78rem", fontWeight: 700, color: "var(--ht-ink-muted)" }}>
                  Tỉnh thành
                </p>
                <div className="filter-check-list">
                  {opts.provinces.map((prov) => (
                    <label key={prov} className="filter-check-item">
                      <input
                        type="checkbox"
                        checked={selectedProvinces.includes(prov)}
                        onChange={() => toggleMultiParam("province", prov)}
                      />
                      <span>{prov}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}

            {opts && opts.destinations.length > 0 && (
              <div style={{ marginBottom: "0.75rem" }}>
                <p style={{ margin: "0 0 0.35rem", fontSize: "0.78rem", fontWeight: 700, color: "var(--ht-ink-muted)" }}>
                  Điểm đến
                </p>
                <div className="filter-check-list">
                  {opts.destinations.map((dest) => (
                    <label key={dest.id} className="filter-check-item">
                      <input
                        type="checkbox"
                        checked={selectedDestinations.includes(dest.slug)}
                        onChange={() => toggleMultiParam("destination", dest.slug)}
                      />
                      <span>{dest.name}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}

            {opts && opts.departureCities.length > 0 && (
              <div className="filter-field">
                <label htmlFor="filter-departure-city">Nơi khởi hành</label>
                <select
                  id="filter-departure-city"
                  value={selectedDepartureCities[0] || ""}
                  onChange={(e) => setSingleParam("departureCity", e.target.value)}
                >
                  <option value="">Tất cả điểm khởi hành</option>
                  {opts.departureCities.map((city) => (
                    <option key={city} value={city}>
                      {city}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </section>

          {/* 2. Loại trải nghiệm */}
          {opts && opts.activities.length > 0 && (
            <section className="filter-section" aria-label="Loại trải nghiệm">
              <h3 className="filter-section-title">Loại trải nghiệm</h3>
              <div className="filter-check-list">
                {opts.activities.map((act) => (
                  <label key={act.id} className="filter-check-item">
                    <input
                      type="checkbox"
                      checked={selectedActivities.includes(act.slug)}
                      onChange={() => toggleMultiParam("activity", act.slug)}
                    />
                    <span>{act.name}</span>
                  </label>
                ))}
              </div>
            </section>
          )}

          {/* 3. Khoảng giá */}
          <section className="filter-section" aria-label="Khoảng giá">
            <h3 className="filter-section-title">Khoảng giá</h3>
            <div className="filter-pills">
              {priceRanges.map((range) => {
                const active =
                  String(range.minPriceVnd ?? "") === minPriceVnd &&
                  String(range.maxPriceVnd ?? "") === maxPriceVnd &&
                  Boolean(minPriceVnd || maxPriceVnd);
                return (
                  <button
                    key={range.key}
                    type="button"
                    className={`filter-pill-btn ${active ? "is-active" : ""}`}
                    aria-pressed={active}
                    onClick={() => selectPriceRange(range.minPriceVnd, range.maxPriceVnd)}
                  >
                    {range.label}
                  </button>
                );
              })}
            </div>
          </section>

          {/* 4. Thời gian */}
          <section className="filter-section" aria-label="Thời gian">
            <h3 className="filter-section-title">Thời gian</h3>
            <div className="filter-pills">
              {durationOptions.map((dur) => {
                const active = durationBucket === dur.key;
                return (
                  <button
                    key={dur.key}
                    type="button"
                    className={`filter-pill-btn ${active ? "is-active" : ""}`}
                    aria-pressed={active}
                    onClick={() => setSingleParam("durationBucket", active ? "" : dur.key)}
                  >
                    {dur.label}
                  </button>
                );
              })}
            </div>
          </section>

          {/* 5. Độ khó */}
          <section className="filter-section" aria-label="Độ khó">
            <h3 className="filter-section-title">Độ khó</h3>
            <div className="filter-check-list">
              {fitnessLevels.map((fit) => (
                <label key={fit.value} className="filter-check-item">
                  <input
                    type="checkbox"
                    checked={selectedFitness.includes(fit.value)}
                    onChange={() => toggleMultiParam("fitnessLevel", fit.value)}
                  />
                  <span>{fit.label}</span>
                </label>
              ))}
            </div>
          </section>

          {/* 6. Ngày khởi hành, Số người, Độ tuổi */}
          <section className="filter-section" aria-label="Lịch khởi hành và nhóm khách">
            <h3 className="filter-section-title">Lịch &amp; Nhóm khách</h3>
            <div className="filter-field" style={{ marginBottom: "0.65rem" }}>
              <label htmlFor="filter-date">Ngày khởi hành</label>
              <input
                id="filter-date"
                type="date"
                value={date}
                onChange={(e) => setSingleParam("date", e.target.value)}
              />
            </div>

            <div style={{ marginBottom: "0.65rem" }}>
              <p style={{ margin: "0 0 0.35rem", fontSize: "0.78rem", fontWeight: 700, color: "var(--ht-pine-900)" }}>
                Số người tham gia
              </p>
              <div className="filter-pills">
                {GUEST_PRESETS.map((preset) => {
                  const active = minSeats === preset.value;
                  return (
                    <button
                      key={preset.value}
                      type="button"
                      className={`filter-pill-btn ${active ? "is-active" : ""}`}
                      aria-pressed={active}
                      onClick={() => setSingleParam("minSeats", active ? "" : preset.value)}
                    >
                      {preset.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="filter-field">
              <label htmlFor="filter-age">Độ tuổi phù hợp</label>
              <input
                id="filter-age"
                type="number"
                min={1}
                max={100}
                placeholder="VD: 25"
                value={age}
                onChange={(e) => setSingleParam("age", e.target.value)}
              />
            </div>
          </section>

          {/* 7. Đánh giá */}
          <section className="filter-section" aria-label="Đánh giá tối thiểu">
            <h3 className="filter-section-title">Đánh giá</h3>
            <div className="filter-pills">
              {RATING_PRESETS.map((preset) => {
                const active = rating === preset.value;
                return (
                  <button
                    key={preset.value}
                    type="button"
                    className={`filter-pill-btn ${active ? "is-active" : ""}`}
                    aria-pressed={active}
                    onClick={() => setSingleParam("rating", active ? "" : preset.value)}
                  >
                    {preset.label}
                  </button>
                );
              })}
            </div>
          </section>

          {/* 8. Hướng dẫn viên & Tùy chọn thêm */}
          <section className="filter-section" aria-label="Hướng dẫn viên và tình trạng chỗ">
            <h3 className="filter-section-title">Tùy chọn thêm</h3>
            {opts && opts.guides.length > 0 && (
              <div className="filter-field" style={{ marginBottom: "0.65rem" }}>
                <label htmlFor="filter-guide">Hướng dẫn viên</label>
                <select
                  id="filter-guide"
                  value={guide}
                  onChange={(e) => setSingleParam("guide", e.target.value)}
                >
                  <option value="">Tất cả hướng dẫn viên</option>
                  {opts.guides.map((g) => (
                    <option key={g.id} value={g.slug}>
                      {g.fullName}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="filter-check-list">
              <label className="filter-check-item">
                <input
                  type="checkbox"
                  checked={availableOnly === "true"}
                  onChange={(e) => setSingleParam("availableOnly", e.target.checked ? "true" : "")}
                />
                <span>Chỉ hiển thị tour còn chỗ</span>
              </label>
              <label className="filter-check-item">
                <input
                  type="checkbox"
                  checked={featured === "true"}
                  onChange={(e) => setSingleParam("featured", e.target.checked ? "true" : "")}
                />
                <span>Tour nổi bật</span>
              </label>
            </div>
          </section>

          {chips.length > 0 && (
            <div style={{ paddingTop: "0.75rem" }}>
              <button type="button" className="secondary-button" style={{ width: "100%" }} onClick={resetFilters}>
                Xóa tất cả bộ lọc
              </button>
            </div>
          )}
        </aside>

        {/* RIGHT TOUR LIST */}
        <section className="tours-main" aria-label="Danh sách tour">
          <div className="tours-toolbar">
            <div className="tours-toolbar-group">
              <button
                type="button"
                className="tours-mobile-filter-btn"
                aria-expanded={drawerOpen}
                aria-controls="tours-filter-sidebar"
                onClick={() => setDrawerOpen(true)}
              >
                <SlidersHorizontal size={15} aria-hidden="true" />
                Bộ lọc {chips.length > 0 ? `(${chips.length})` : ""}
              </button>
              {toursQuery.data && (
                <span role="status" style={{ fontSize: "0.9rem", fontWeight: 600, color: "var(--ht-pine-900)" }}>
                  {toursQuery.data.meta.totalItems} hành trình phù hợp
                </span>
              )}
            </div>

            <div className="tours-toolbar-group">
              <div className="filter-field" style={{ flexDirection: "row", alignItems: "center", gap: "0.45rem" }}>
                <label htmlFor="tour-sort-select" style={{ whiteSpace: "nowrap" }}>Sắp xếp</label>
                <select
                  id="tour-sort-select"
                  value={sort}
                  onChange={(e) => setSingleParam("sort", e.target.value)}
                >
                  <option value="popular">Phổ biến nhất</option>
                  <option value="price_asc">Giá thấp đến cao</option>
                  <option value="price_desc">Giá cao đến thấp</option>
                  <option value="rating_desc">Đánh giá cao nhất</option>
                  <option value="departure_asc">Khởi hành gần nhất</option>
                  <option value="newest">Mới nhất</option>
                </select>
              </div>
              <button
                type="button"
                className="secondary-button"
                style={{ padding: "0.5rem 0.85rem" }}
                aria-pressed={!listView}
                onClick={() => setSingleParam("view", "")}
              >
                Lưới
              </button>
              <button
                type="button"
                className="secondary-button"
                style={{ padding: "0.5rem 0.85rem" }}
                aria-pressed={listView}
                onClick={() => setSingleParam("view", "list")}
              >
                Danh sách
              </button>
            </div>
          </div>

          {/* Active Filter Chips */}
          {chips.length > 0 && (
            <div className="active-chips-bar" aria-label="Bộ lọc đang áp dụng">
              {chips.map((chip) => (
                <span key={chip.id} className="filter-chip">
                  <span>{chip.label}</span>
                  <button type="button" aria-label={`Bỏ lọc ${chip.label}`} onClick={chip.onRemove}>
                    <X size={13} aria-hidden="true" />
                  </button>
                </span>
              ))}
              <button type="button" className="clear-all-chips-btn" onClick={resetFilters}>
                Xóa tất cả bộ lọc
              </button>
            </div>
          )}

          {toursQuery.isLoading && (
            <div className="state" aria-live="polite">
              Đang tải danh sách hành trình…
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
              <div className={`tours-grid-2col ${listView ? "tour-list" : ""}`}>
                {toursQuery.data.items.map((tour) => (
                  <TourCard key={tour.id} tour={tour} />
                ))}
              </div>
              {toursQuery.data.meta.totalPages > 1 && (
                <nav className="pagination" aria-label="Phân trang danh sách tour">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setSingleParam("page", String(page - 1))}
                  >
                    ← Trang trước
                  </button>
                  <span>
                    Trang {toursQuery.data.meta.page} / {toursQuery.data.meta.totalPages} ({toursQuery.data.meta.totalItems} tour)
                  </span>
                  <button
                    type="button"
                    disabled={page >= toursQuery.data.meta.totalPages}
                    onClick={() => setSingleParam("page", String(page + 1))}
                  >
                    Trang sau →
                  </button>
                </nav>
              )}
            </>
          )}
        </section>
      </div>
    </main>
  );
}
