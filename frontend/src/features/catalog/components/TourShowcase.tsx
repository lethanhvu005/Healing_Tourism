import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Compass } from "lucide-react";
import type { Tour } from "../../../services/api/catalogApi";
import { formatVnd } from "../../../utils/format";
import CatalogImage from "./CatalogImage";

export default function TourShowcase({ tours }: { tours: Tour[] }) {
  const [selected, setSelected] = useState("");
  const start = useRef(0);
  // Keep the cover stable when the catalogue below is filtered or paginated.
  const [slides] = useState(() => tours.filter(t => t.coverImage?.url || t.destination?.heroImageUrl));
  const index = Math.max(0, slides.findIndex(t => t.id === selected));
  const tour = slides[index];
  if (!tour) return null;
  const move = (step: number) => setSelected(slides[(index + step + slides.length) % slides.length].id);
  const title = tour.destination?.name || tour.title;
  return (
    <section className="voyage" aria-label="Khám phá hành trình"
      onTouchStart={e => { start.current = e.touches[0].clientX; }}
      onTouchEnd={e => {
        const dx = e.changedTouches[0].clientX - start.current;
        if (Math.abs(dx) > 66) move(dx < 0 ? 1 : -1);
      }}>
      <CatalogImage key={tour.id} src={tour.coverImage?.url || tour.destination?.heroImageUrl}
        className="voyage-scene" panorama eager sizes="100vw" alt="" />
      <div className="voyage-top">
        <span><Compass size={23}/> Khám phá tour</span>
        <span>{String(index + 1).padStart(2, "0")} <i/> {String(slides.length).padStart(2, "0")}</span>
      </div>
      <div className="voyage-story" aria-live="polite" key={"story-" + tour.id}>
        <p>{tour.durationDays} ngày{!!tour.durationNights && " " + tour.durationNights + " đêm"} · {formatVnd(tour.basePriceVnd)} / người</p>
        <h2 className={title.length > 22 ? "long-title" : ""}>{title}</h2>
        <Link to={"/tours/" + tour.slug}>{tour.title}<ArrowUpRight size={22}/></Link>
      </div>
      <div className="voyage-foot">
        <button onClick={() => document.getElementById("tour-index")?.scrollIntoView({block:"start"})}>
          <ArrowDown size={19}/> Tìm &amp; lọc tour
        </button>
        {slides.length > 1 && <div className="voyage-reel">
          <button aria-label="Hành trình trước" onClick={() => move(-1)}><ArrowLeft/></button>
          {slides.slice(0, Math.min(slides.length, 3)).map((_, offset) => {
            const item = slides[(index + offset) % slides.length];
            return <button key={item.id} aria-label={item.title} aria-pressed={!offset} onClick={() => setSelected(item.id)}>
              <CatalogImage src={item.coverImage?.url || item.destination?.heroImageUrl} sizes="110px" alt=""/>
            </button>;
          })}
          <button aria-label="Hành trình tiếp theo" onClick={() => move(1)}><ArrowRight/></button>
        </div>}
      </div>
    </section>
  );
}
