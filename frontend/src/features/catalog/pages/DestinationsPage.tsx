import { useLayoutEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Compass, LayoutGrid, List, MapPin, Search, ShieldCheck, X } from "lucide-react";
import { fetchDestinations, type Destination } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import CatalogImage from "../components/CatalogImage";
import "../styles/catalog.css";
import "../styles/destinations.css";

const REGION_MAP = new Map([
  ["NORTH", "Miền Bắc"],
  ["NORTHWEST", "Tây Bắc"],
  ["NORTHEAST", "Đông Bắc"],
  ["CENTRAL", "Miền Trung"],
  ["HIGHLANDS", "Tây Nguyên"],
  ["SOUTH", "Miền Nam"],
  ["SOUTHWEST", "Tây Nam Bộ"],
  ["SOUTHEAST", "Đông Nam Bộ"],
  ["MEKONG", "Đồng bằng sông Cửu Long"],
]);

function normalize(value: string) {
  return value.trim().toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d");
}

function destSrc(dest: Destination): string | undefined {
  return dest.heroImageUrl || dest.hero_image_url || "/assets/tea-hills-bg.jpg";
}

const filmSize = 4;
const scenicTitles = new Map([
  ["son-tra-da-nang", "Sơn Trà"],
  ["da-lat-ho-tuyen-lam", "Tuyền Lâm"],
  ["rung-truc-yen-tu", "Yên Tử"],
  ["suoi-ngoc-cuc-phuong", "Suối Ngọc"],
]);

export default function Destinations() {
  const [params, setParams] = useSearchParams();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const shellRef = useRef<HTMLDivElement>(null);

  // Account for the actual sticky bar, including font changes and mobile layout.
  useLayoutEffect(() => {
    const shell = shellRef.current;
    const header = document.querySelector(".site-header");
    if (!shell || !header) return;
    const measure = () => {
      shell.style.setProperty("--dest-header", header.getBoundingClientRect().height + "px");
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(header, { box: "border-box" });
    return () => observer.disconnect();
  }, []);

  const query = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
  });

  const allDestinations = query.data ?? [];
  const region = params.get("region") || "";
  const keyword = params.get("q") || "";
  const isListView = params.get("view") === "list";
  const search = normalize(keyword);

  const available = new Set(allDestinations.map((d) => d.region).filter((r): r is string => Boolean(r)));
  const options = [...REGION_MAP.keys()]
    .filter((key) => available.has(key))
    .concat([...available].filter((key) => !REGION_MAP.has(key)));

  const filtered = allDestinations.filter(
    (d) => (!region || d.region === region) && (!search || normalize(`${d.name} ${d.province}`).includes(search)),
  );

  const featured = Array.from(scenicTitles.keys())
    .map((slug) => allDestinations.find((item) => item.slug === slug))
    .filter((item): item is Destination => item !== undefined);
  // Keep the original opening sequence, then include every published destination.
  const spotlightPool = [...featured, ...allDestinations.filter((item) => !scenicTitles.has(item.slug))];
  const safeIndex = Math.max(0, spotlightPool.findIndex((item) => item.id === selectedId));
  const spotlight = spotlightPool[safeIndex];
  const title = spotlight ? scenicTitles.get(spotlight.slug) ?? spotlight.name : "";
  const start = Math.min(Math.floor(safeIndex / filmSize) * filmSize, Math.max(0, spotlightPool.length - filmSize));
  const frames = spotlightPool.slice(start, start + filmSize);

  function step(direction: number) {
    const count = spotlightPool.length;
    const next = spotlightPool[(safeIndex + direction + count) % count];
    if (next) setSelectedId(next.id);
  }

  const summit = allDestinations.find((item) => item.slug === "dinh-ban-co-da-nang");
  const ridge = spotlight?.slug === "son-tra-da-nang" && destSrc(spotlight) === "/assets/dest-sontra-peninsula.jpg";

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: key === "q" });
  }

  function toggleView() {
    update("view", isListView ? "" : "list");
  }

  return (
    <div ref={shellRef} className="dest-page-shell">
      {/* FULL-BLEED EDITORIAL SCENIC HERO */}
      {spotlight && (
        <section className="dest-hero" aria-label="Điểm đến nổi bật">
          <div className="dest-hero-geo">
            <MapPin size={16} aria-hidden="true" />
            <span>{spotlight.province}</span>
            <span className="dest-geo-sep">/</span>
            <span>Việt Nam</span>
          </div>

          <div className={ridge ? "dest-hero-scenery has-ridge" : "dest-hero-scenery"}>
            <CatalogImage key={spotlight.id} src={destSrc(spotlight)} alt="" eager className="dest-hero-img" sizes="100vw" />
            <h1 key={spotlight.slug} className="dest-hero-title" data-long={title.length > 14} aria-live="polite" title={title}>
              {title}
            </h1>
            {ridge && (
              <CatalogImage src={destSrc(spotlight)} alt="" eager className="dest-hero-img dest-ridge" sizes="100vw" />
            )}
          </div>

          {ridge && summit && (
            <Link to={`/destinations/${summit.slug}`} className="dest-hero-hotspot">
              <span className="dest-hotspot-dot" aria-hidden="true" />
              <span>{summit.name}</span>
            </Link>
          )}

          <div className="dest-hero-foreground">
            <div className="dest-hero-lead">
              {spotlight.summary && <p>{spotlight.summary}</p>}
              <div>
                <Link to={`/destinations/${spotlight.slug}`} className="dest-cta-primary">
                  <Compass size={19} aria-hidden="true" />
                  <span>Khám phá ngay</span>
                </Link>
              </div>
            </div>

            {spotlightPool.length > 1 && (
              <div className="dest-hero-strip" aria-label="Chuyển điểm đến nổi bật">
                <div className="dest-film-label">
                  <strong>Điểm đến nổi bật</strong>
                  <div className="dest-film-controls">
                    {spotlightPool.length > filmSize && (
                      <button type="button" aria-label="Điểm đến trước" onClick={() => step(-1)}>
                        <ChevronLeft size={18} />
                      </button>
                    )}
                    <span>
                      {String(safeIndex + 1).padStart(2, "0")} / {String(spotlightPool.length).padStart(2, "0")}
                    </span>
                    {spotlightPool.length > filmSize && (
                      <button type="button" aria-label="Điểm đến tiếp theo" onClick={() => step(1)}>
                        <ChevronRight size={18} />
                      </button>
                    )}
                  </div>
                </div>
                <div className="dest-film-frames">
                  {frames.map((item) => {
                    const active = item.id === spotlight.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        className="dest-film-btn"
                        aria-label={`Xem ${item.name}`}
                        aria-pressed={active}
                        onClick={() => setSelectedId(item.id)}
                      >
                        <CatalogImage src={destSrc(item)} alt="" eager sizes="120px" />
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* DIRECTORY & ASYMMETRIC BENTO GRID */}
      <main className="dest-directory page" id="destinations-directory">
        {!spotlight && (
          <div style={{ marginBottom: "1.5rem" }}>
            <p className="eyebrow">Explore Việt Nam</p>
            <h1>Điểm đến chữa lành</h1>
          </div>
        )}

        <div className="dest-titlebar">
          <h2>Theo vùng miền</h2>

          <div className="dest-toolbar-right">
            <div className="dest-filters" role="group" aria-label="Vùng miền">
              <button
                type="button"
                className={`dest-filter-btn ${!region ? "is-active" : ""}`}
                aria-pressed={!region}
                onClick={() => update("region", "")}
              >
                Tất cả
              </button>
              {options.map((value) => {
                const active = region === value;
                return (
                  <button
                    key={value}
                    type="button"
                    className={`dest-filter-btn ${active ? "is-active" : ""}`}
                    aria-pressed={active}
                    onClick={() => update("region", value)}
                  >
                    {REGION_MAP.get(value) || value}
                  </button>
                );
              })}
              <button
                type="button"
                className="dest-view-toggle"
                aria-label={isListView ? "Chuyển sang dạng lưới" : "Chuyển sang dạng danh sách"}
                aria-pressed={isListView}
                onClick={toggleView}
              >
                {isListView ? <LayoutGrid size={19} aria-hidden="true" /> : <List size={19} aria-hidden="true" />}
                <span>{isListView ? "Lưới" : "Danh sách"}</span>
              </button>
            </div>

            <div className="dest-search">
              <Search size={17} aria-hidden="true" />
              <input
                aria-label="Tìm điểm đến, tỉnh thành"
                placeholder="Tìm điểm đến, tỉnh thành"
                value={keyword}
                onChange={(event) => update("q", event.target.value)}
              />
              {keyword && (
                <button type="button" aria-label="Xóa tìm kiếm" onClick={() => update("q", "")}>
                  <X size={16} />
                </button>
              )}
            </div>
          </div>
        </div>

        <span className="sr-only" role="status">
          {query.isLoading ? "Đang tải điểm đến…" : `${filtered.length} điểm đến`}
        </span>

        <QueryState
          error={query.error}
          empty={!query.isLoading && !query.error && filtered.length === 0}
          onReset={region || keyword ? () => setParams({}) : undefined}
          onRetry={() => void query.refetch()}
        />

        <div className={`destination-grid dest-bento-grid ${isListView ? "is-list" : ""}`} aria-busy={query.isLoading}>
          {query.isLoading && Array.from({ length: 4 }, (_, i) => <div key={i} className="catalog-skeleton dest-skeleton" />)}
          {filtered.map((place, index) => (
            <Link className="destination-card" key={place.id} to={`/destinations/${place.slug}`}>
              <CatalogImage
                src={destSrc(place)}
                alt={place.name}
                eager={index < 3}
                sizes="(min-width: 1560px) 780px, (min-width: 980px) 56vw, (min-width: 740px) 48vw, 94vw"
              />
              {typeof place.openTourCount === "number" && (
                <span className="dest-card-badge">
                  {place.isVerifiedSafe && <ShieldCheck size={14} aria-hidden="true" />}
                  <span>{place.openTourCount} tour còn chỗ</span>
                </span>
              )}
              <div className="dest-card-label">
                <span className="dest-card-meta">
                  <MapPin size={15} aria-hidden="true" />
                  <span>
                    {place.province}
                    {place.region ? ` · ${REGION_MAP.get(place.region) || place.region}` : ""}
                  </span>
                </span>
                <h3>{place.name}</h3>
                <p className="dest-card-summary">{place.summary}</p>
                <span className="dest-card-tours-hint">
                  {place.openTourCount ?? 0} hành trình có lịch còn chỗ →
                </span>
              </div>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
