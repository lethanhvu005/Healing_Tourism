import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Calendar, Clock3, Heart, MapPin, Mountain, Star, UserCheck } from "lucide-react";
import { type Tour } from "../../../services/api/catalogApi";
import { addFavorite, removeFavorite } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { formatVnd } from "../../../utils/format";
import CatalogImage from "./CatalogImage";
import "../styles/tour-card.css";

const FITNESS_LABELS: Record<string, string> = {
  EASY: "Nhẹ nhàng",
  MODERATE: "Trung bình",
  CHALLENGING: "Thử thách",
};

interface TourCardProps {
  tour: Tour;
  initialFavorited?: boolean;
  eager?: boolean;
  listView?: boolean;
  lead?: boolean;
  comparing?: boolean;
  compareFull?: boolean;
  onCompare?: () => void;
}

export default function TourCard({ tour, initialFavorited = false, eager, listView, lead, comparing, compareFull, onCompare }: TourCardProps) {
  const image = tour.coverImage?.url || tour.destination?.heroImageUrl;
  const hasReviews = (tour.verifiedReviewCount ?? 0) > 0;
  const auth = useAuthSession({ refetchOnMount: false });
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [favorited, setFavorited] = useState(initialFavorited);

  const favMut = useMutation({
    mutationFn: async (next: boolean) => {
      if (next) await addFavorite(tour.id);
      else await removeFavorite(tour.id);
    },
    onMutate: (next) => {
      setFavorited(next);
    },
    onError: (_err, next) => {
      setFavorited(!next);
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: privateQueryKeys.root() });
    },
  });

  const handleToggleFavorite = () => {
    if (!auth.data) {
      navigate(`/login?next=${encodeURIComponent(`/tours/${tour.slug}`)}`);
      return;
    }
    favMut.mutate(!favorited);
  };

  const leadGuide = tour.assignedGuides?.[0];
  const difficultyLabel = tour.fitness_level ? FITNESS_LABELS[tour.fitness_level] || tour.fitness_level : "";

  const details = `/tours/${tour.slug}`;
  const departure = tour.nextOpenDeparture;
  const suffix = ` ${tour.durationDays}N${tour.durationNights}Đ`;
  const title = !listView && tour.durationNights && tour.title.endsWith(suffix)
    ? tour.title.slice(0, -suffix.length)
    : tour.title;
  const sizes = listView
    ? "(max-width: 659px) 32vw, (min-width: 1560px) 370px, 28vw"
    : lead ? "(min-width: 1000px) 62vw, 94vw"
    : onCompare ? "(min-width: 1000px) 31vw, (min-width: 660px) 46vw, 94vw"
    : "(min-width: 1560px) 370px, (min-width: 1300px) 24vw, (min-width: 1025px) 33vw, (min-width: 660px) 45vw, 94vw";
  return (
    <article className="tour-card">
      <div className="tour-card-media">
        <Link to={details} aria-label={`Xem chi tiết ${tour.title}`}>
          <CatalogImage src={image} alt={tour.coverImage?.altText || tour.title} sizes={sizes} eager={eager} />
          <span className="tour-duration">
            <Clock3 size={14} aria-hidden="true" />
            {tour.durationDays} ngày{!!tour.durationNights && ` ${tour.durationNights} đêm`}
          </span>
        </Link>
        {onCompare && <button type="button" className="atlas-pick" aria-pressed={comparing}
          disabled={!comparing && compareFull} onClick={onCompare} aria-label={"So sánh " + tour.title}>
          {comparing ? "✓ Đã chọn" : "+ So sánh"}
        </button>}
        <button type="button" className="tour-card-fav-btn"
          aria-pressed={favorited}
          aria-label={favorited ? `Bỏ yêu thích ${tour.title}` : `Lưu yêu thích ${tour.title}`}
          disabled={favMut.isPending} onClick={handleToggleFavorite}>
          <Heart size={18} fill={favorited ? "currentColor" : "none"} aria-hidden="true" />
        </button>
      </div>
      <div className="tour-card-body">
        <div className="tour-facts">
          {tour.destination?.name && <span><MapPin size={15} aria-hidden="true" />{tour.destination.name}</span>}
          {difficultyLabel && <span><Mountain size={15} aria-hidden="true" />{difficultyLabel}</span>}
        </div>
        <Link to={details} className="tour-card-title-link"><h3>{title}</h3></Link>
        <p className="tour-summary">{tour.summary}</p>
        {departure && (
          <span className="tour-lead">
            <Calendar size={15} aria-hidden="true" />
            {departure.startDate.split("-").reverse().join("/")} · Còn {departure.remainingSeats} chỗ
          </span>
        )}
        {leadGuide && (
          <Link to={`/guides/${leadGuide.slug}`} className="tour-lead">
            <UserCheck size={15} aria-hidden="true" /> HDV: {leadGuide.fullName}
          </Link>
        )}
        <span className="tour-rating">
          <Star size={15} aria-hidden="true" fill={hasReviews ? "#f9b84b" : "none"} />
          {hasReviews ? `${tour.verifiedRatingAvg} (${tour.verifiedReviewCount} đánh giá)` : "Chưa có đánh giá"}
        </span>
        <div className="tour-card-footer">
          <strong>{formatVnd(tour.basePriceVnd)}</strong>
          <Link to={details} className="tour-card-detail-link">
            Xem chi tiết <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>
      </div>
    </article>
  );
}
