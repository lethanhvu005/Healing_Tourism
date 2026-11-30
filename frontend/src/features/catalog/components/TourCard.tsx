import { Link } from "react-router-dom";
import { type Tour } from "../../../services/api/catalogApi";
import { formatVnd } from "../../../utils/format";

export default function TourCard({ tour }: { tour: Tour }) {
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
            {tour.durationDays} ngày ·{" "}
            {hasReviews ? `${tour.verifiedRatingAvg}★ (${tour.verifiedReviewCount})` : "Chưa có đánh giá"}
          </span>
          <strong>{formatVnd(tour.basePriceVnd)}</strong>
        </div>
      </div>
    </Link>
  );
}
