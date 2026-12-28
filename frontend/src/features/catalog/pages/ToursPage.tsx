import { useCallback, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Search, ArrowUpDown, LayoutGrid, List, SlidersHorizontal, X } from "lucide-react";
import {
  fetchTourFilterOptions,
  fetchToursPage,
  type Tour, type TourQueryParams,
} from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import TourShowcase from "../components/TourShowcase";
import TourCard from "../components/TourCard";
import Dialog from "../../../components/ui/Dialog";
import { formatVnd } from "../../../utils/format";
import { Link } from "react-router-dom";
import "../styles/explore.css";
import { FilterChoices, FilterGroup, TourFilters } from "../components/TourFilters";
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
  const [showIntro] = useState(() => !searchPage && !params.toString());
  const [drawerOpen, setDrawerOpen] = useState(false);

  const [pair, setPair] = useState<Tour[]>([]);
  const [comparing, setComparing] = useState(false);
  function toggleTour(tour: Tour) {
    setPair(current => current.some(t => t.id === tour.id)
      ? current.filter(t => t.id !== tour.id)
      : current.length < 2 ? [...current, tour] : current);
  }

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
    placeholderData: keepPreviousData,
  });

  const closeDrawer = useCallback(() => setDrawerOpen(false), []);

  const setSingleParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (key === "fitnessLevel") next.delete("fitness");
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page" && key !== "view") next.delete("page");
    setParams(next);
  };

  const toggleMultiParam = (key: string, item: string) => {
    const current = key === "province" ? selectedProvinces : splitCsv(params.get(key) || "");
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

  // Some database labels include a comma, e.g. "Đà Lạt, Lâm Đồng".
  const selectedProvinces = province.split(/,(?! )/).filter(Boolean);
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
        next.delete("minPrice");
        next.delete("maxPrice");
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
    <main className="content page catalog-page atlas-page">
      {showIntro && !toursQuery.error && (toursQuery.data
        ? <TourShowcase tours={toursQuery.data.items}/>
        : <div className="voyage catalog-skeleton" aria-label="Đang tải hành trình"/>)}
      <header id="tour-index" className="explore-heading">
        <h1>{searchPage ? "Tìm kiếm" : "Bạn muốn"} <em>{searchPage ? "hành trình" : "đi đâu?"}</em></h1>
        <form role="search" onSubmit={event => {
          event.preventDefault();
          setSingleParam("q", String(new FormData(event.currentTarget).get("q") || "").trim());
        }}>
          <input key={q} name="q" type="search" aria-label="Tìm tour" defaultValue={q} placeholder="Tên tour hoặc điểm đến" />
          <button aria-label="Tìm kiếm"><Search size={20}/></button>
        </form>
      </header>
      <div className="explore-tabs" role="group" aria-label="Thời lượng">
        {[{key: "", label: "Tất cả"}, ...durationOptions].map(option =>
          <button key={option.key} aria-pressed={durationBucket === option.key}
            onClick={() => setSingleParam("durationBucket", option.key)}>{option.label}</button>)}
      </div>
      <div className="tours-layout">
        <TourFilters open={drawerOpen} onClose={closeDrawer} count={toursQuery.isPlaceholderData ? undefined : toursQuery.data?.meta.totalItems}>
          {optionsQuery.isLoading && <div className="catalog-skeleton filter-pending" aria-label="Đang tải bộ lọc" />}
          <QueryState error={optionsQuery.error} onRetry={() => void optionsQuery.refetch()} />
          {!!opts?.destinations.length && (
            <FilterGroup title="Điểm đến" expanded>
              <FilterChoices options={opts.destinations.map(d => ({ value: d.slug, label: d.name }))}
                selected={selectedDestinations} onToggle={value => toggleMultiParam("destination", value)} />
            </FilterGroup>
          )}
          {!!opts?.provinces.length && (
            <FilterGroup title="Tỉnh thành" expanded={!!province}>
              <FilterChoices options={opts.provinces.map(value => ({ value, label: value }))}
                selected={selectedProvinces} onToggle={value => toggleMultiParam("province", value)} />
            </FilterGroup>
          )}
          <FilterGroup title="Khoảng giá" expanded>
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
          </FilterGroup>

          <FilterGroup title="Thời gian" expanded={!!durationBucket}>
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
          </FilterGroup>

          <FilterGroup title="Độ khó" expanded>
            <FilterChoices options={fitnessLevels} selected={selectedFitness}
              onToggle={value => toggleMultiParam("fitnessLevel", value)} />
          </FilterGroup>

          {!!opts?.activities.length && (
            <FilterGroup title="Loại trải nghiệm" expanded={!!activity}>
              <FilterChoices options={opts.activities.map(a => ({ value: a.slug, label: a.name }))}
                selected={selectedActivities} onToggle={value => toggleMultiParam("activity", value)} />
            </FilterGroup>
          )}

          <FilterGroup title="Lịch &amp; Nhóm khách" expanded={!!(date || minSeats || age || departureCity)}>
            <div className="filter-field" style={{ marginBottom: "0.65rem" }}>
              {!!opts?.departureCities.length && (
                <>
                  <label htmlFor="filter-departure-city">Nơi khởi hành</label>
                  <select id="filter-departure-city" value={selectedDepartureCities[0] || ""}
                    onChange={event => setSingleParam("departureCity", event.target.value)}>
                    <option value="">Tất cả điểm khởi hành</option>
                    {opts.departureCities.map(city => <option key={city}>{city}</option>)}
                  </select>
                </>
              )}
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
          </FilterGroup>

          <FilterGroup title="Đánh giá" expanded={!!rating}>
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
          </FilterGroup>

          <FilterGroup title="Tùy chọn thêm" expanded={!!(availableOnly || featured || guide)}>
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
          </FilterGroup>

          {chips.length > 0 && (
            <div style={{ paddingTop: "0.75rem" }}>
              <button type="button" className="secondary-button" style={{ width: "100%" }} onClick={resetFilters}>
                Xóa tất cả bộ lọc
              </button>
            </div>
          )}
        </TourFilters>

        {/* RIGHT TOUR LIST */}
        <section className="tours-main" aria-label="Danh sách tour">
          <div className="tours-toolbar">
            <span className="tours-count" role="status">
              {toursQuery.isPlaceholderData ? "Đang cập nhật…" : toursQuery.data &&
                <><strong>{toursQuery.data.meta.totalItems}</strong> hành trình phù hợp</>}
            </span>
            <div className="tours-toolbar-group">
              <button type="button" className="tours-mobile-filter-btn"
                aria-expanded={drawerOpen} aria-controls="tours-filter-sidebar" onClick={() => setDrawerOpen(true)}>
                <SlidersHorizontal size={16} aria-hidden="true" />
                Bộ lọc {chips.length > 0 ? `(${chips.length})` : ""}
              </button>
              <div className="tours-sort">
                <ArrowUpDown size={16} aria-hidden="true" />
                <select id="tour-sort-select" aria-label="Sắp xếp" value={sort}
                  onChange={event => setSingleParam("sort", event.target.value)}>
                  <option value="popular">Phổ biến nhất</option>
                  <option value="price_asc">Giá thấp đến cao</option>
                  <option value="price_desc">Giá cao đến thấp</option>
                  <option value="rating_desc">Đánh giá cao nhất</option>
                  <option value="departure_asc">Khởi hành gần nhất</option>
                  <option value="newest">Mới nhất</option>
                </select>
              </div>
              <div className="tours-views" role="group" aria-label="Kiểu hiển thị">
                <button type="button" aria-label="Lưới" title="Lưới" aria-pressed={!listView}
                  onClick={() => setSingleParam("view", "")}><LayoutGrid size={18} /></button>
                <button type="button" aria-label="Danh sách" title="Danh sách" aria-pressed={listView}
                  onClick={() => setSingleParam("view", "list")}><List size={19} /></button>
              </div>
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
            <div className={`tours-grid ${listView ? "tour-list" : ""}`} aria-busy="true">
              <span className="sr-only" role="status">Đang tải danh sách hành trình…</span>
              {Array.from({ length: 6 }, (_, i) => <div key={i} className="catalog-skeleton" />)}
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
              <div aria-busy={toursQuery.isPlaceholderData} className={`tours-grid ${listView ? "tour-list" : ""}`}>
                {toursQuery.data.items.map((tour, index) => (
                  <TourCard key={tour.id} tour={tour} eager={!showIntro && index < 3} listView={listView}
                    lead={index === 0 && (toursQuery.data?.items.length ?? 0) >= 3}
                    comparing={pair.some(t => t.id === tour.id)}
                    compareFull={pair.length === 2} onCompare={() => toggleTour(tour)} />
                ))}
              </div>
              {toursQuery.data.meta.totalPages > 1 && (
                <nav className="pagination" aria-label="Phân trang danh sách tour">
                  <button
                    type="button"
                    disabled={toursQuery.isPlaceholderData || page <= 1}
                    onClick={() => setSingleParam("page", String(page - 1))}
                  >
                    ← Trang trước
                  </button>
                  <span>
                    Trang {toursQuery.data.meta.page} / {toursQuery.data.meta.totalPages} ({toursQuery.data.meta.totalItems} tour)
                  </span>
                  <button
                    type="button"
                    disabled={toursQuery.isPlaceholderData || page >= toursQuery.data.meta.totalPages}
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
      {pair.length > 0 && <aside className="atlas-dock" aria-label="Tour đã chọn">
        {pair.map(t => <button key={t.id} onClick={() => toggleTour(t)} aria-label={"Bỏ " + t.title}>
          <span>{t.title}</span><X size={16}/></button>)}
        <button disabled={pair.length < 2} onClick={() => setComparing(true)}>
          {pair.length === 2 ? "So sánh" : "Chọn thêm 1 tour"}
        </button>
      </aside>}
      <Dialog open={comparing} onClose={() => setComparing(false)} titleId="atlas-heading">
        <section className="atlas-table">
          <button aria-label="Đóng" onClick={() => setComparing(false)}><X/></button>
          <h2 id="atlas-heading">So sánh hành trình</h2>
          {pair.map(t => <div key={t.id}>
            <Link to={"/tours/" + t.slug}>{t.title} ↗</Link>
            <strong>{formatVnd(t.basePriceVnd)}</strong>
            <span>{t.destination?.name}</span>
            <span>{t.durationDays} ngày{!!t.durationNights && " " + t.durationNights + " đêm"}</span>
            <span>{t.nextOpenDeparture
              ? t.nextOpenDeparture.startDate.split("-").reverse().join("/") + " · Còn " + t.nextOpenDeparture.remainingSeats + " chỗ"
              : "Chưa có lịch mở bán"}</span>
            <p>{t.summary}</p>
          </div>)}
        </section>
      </Dialog>
    </main>
  );
}
