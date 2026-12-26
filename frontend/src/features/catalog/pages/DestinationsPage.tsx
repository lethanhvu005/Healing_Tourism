import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, CalendarCheck, LayoutGrid, MapPin, Search, X } from "lucide-react";
import { fetchDestinations } from "../../../services/api/catalogApi";
import QueryState from "../../../components/ui/QueryState";
import CatalogHeader from "../components/CatalogHeader";
import CatalogImage from "../components/CatalogImage";

const regions = new Map([
  ["NORTH", "Miền Bắc"], ["NORTHWEST", "Tây Bắc"], ["NORTHEAST", "Đông Bắc"],
  ["CENTRAL", "Miền Trung"], ["HIGHLANDS", "Tây Nguyên"], ["SOUTH", "Miền Nam"],
  ["SOUTHWEST", "Tây Nam Bộ"], ["SOUTHEAST", "Đông Nam Bộ"], ["MEKONG", "Đồng bằng sông Cửu Long"],
]);

function normalize(value: string) {
  return value.trim().toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d");
}

export default function Destinations() {
  const [params, setParams] = useSearchParams();
  const query = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
  });
  const region = params.get("region") || "";
  const keyword = params.get("q") || "";
  const search = normalize(keyword);
  const available = new Set(query.data?.map(d => d.region).filter((r): r is string => !!r));
  const options = [...regions.keys()].filter(key => available.has(key))
    .concat([...available].filter(key => !regions.has(key)));
  const destinations = query.data?.filter(d =>
    (!region || d.region === region) && (!search || normalize(`${d.name} ${d.province}`).includes(search))
  );

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: key === "q" });
  }

  return (
    <main className="content page catalog-page">
      <CatalogHeader destinations title="Điểm đến chữa lành" />
      <div className="places-toolbar">
        <div className="places-regions" role="group" aria-label="Vùng miền">
          <button type="button" aria-pressed={!region} onClick={() => update("region", "")}>
            <LayoutGrid size={16} aria-hidden="true" /> Tất cả
          </button>
          {options.map(value => (
            <button key={value} type="button" aria-pressed={region === value} onClick={() => update("region", value)}>
              {regions.get(value) || value}
            </button>
          ))}
        </div>
        <div className="places-search">
          <Search size={18} aria-hidden="true" />
          <input aria-label="Tìm điểm đến, tỉnh thành" placeholder="Tìm điểm đến, tỉnh thành" value={keyword}
            onChange={event => update("q", event.target.value)} />
          {keyword && <button type="button" aria-label="Xóa tìm kiếm" onClick={() => update("q", "")}><X size={17} /></button>}
        </div>
      </div>
      <span className="sr-only" role="status">
        {query.isLoading ? "Đang tải điểm đến…" : destinations && `${destinations.length} điểm đến`}
      </span>
      <QueryState error={query.error} empty={destinations?.length === 0}
        onReset={region || keyword ? () => setParams({}) : undefined} onRetry={() => void query.refetch()} />
      <div className="destination-grid places-grid" aria-busy={query.isLoading}>
        {query.isLoading && Array.from({ length: 6 }, (_, i) => <div key={i} className="catalog-skeleton" />)}
        {destinations?.map((place, index) => (
          <Link className="destination-card place" key={place.id} to={`/destinations/${place.slug}`}>
            <CatalogImage src={place.heroImageUrl || place.hero_image_url} alt={place.name} eager={index === 0}
              sizes="(min-width: 1560px) 466px, (min-width: 1024px) 30vw, (min-width: 660px) 45vw, 94vw" />
            <span className="place-province"><MapPin size={15} aria-hidden="true" />{place.province}</span>
            <div className="place-info">
              {!!place.openTourCount && <span className="place-open">
                <CalendarCheck size={15} aria-hidden="true" />{place.openTourCount} tour còn chỗ
              </span>}
              <h2>{place.name}</h2>
              <p>{place.summary}</p>
            </div>
            <span className="place-arrow"><ArrowUpRight size={22} aria-hidden="true" /></span>
          </Link>
        ))}
      </div>
    </main>
  );
}
