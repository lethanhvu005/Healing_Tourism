import { Compass, Route } from "lucide-react";
import CatalogImage from "./CatalogImage";
import "../styles/catalog.css";

export default function CatalogHeader({ destinations = false, title }: { destinations?: boolean; title: string }) {
  const Icon = destinations ? Compass : Route;
  return (
    <header className="catalog-banner">
      <CatalogImage
        src={destinations ? "/assets/hero-bg.jpg" : "/assets/alpine-inner.jpg"}
        panorama alt="" sizes="(min-width: 1560px) 1440px, 94vw"
      />
      <div>
        <p><Icon size={17} aria-hidden="true" />{destinations ? "Khám phá Việt Nam" : "Khám phá tour"}</p>
        <h1>{title}</h1>
        <span>{destinations
          ? "Tìm một góc bình yên giữa núi rừng, biển xanh và những miền cao nguyên."
          : "Tìm tour theo điểm đến, thời gian và ngân sách của bạn."}</span>
      </div>
    </header>
  );
}
