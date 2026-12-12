import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Calendar, Heart, Star, UserCheck } from "lucide-react";
import { type Tour } from "../../../services/api/catalogApi";
import { addFavorite, removeFavorite } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { formatVnd } from "../../../utils/format";
import { safeImageUrl } from "../../../utils/safeImageUrl";

const FITNESS_LABELS: Record<string, string> = {
  EASY: "Nhẹ nhàng",
  MODERATE: "Trung bình",
  CHALLENGING: "Thử thách",
};

interface TourCardProps {
  tour: Tour;
  initialFavorited?: boolean;
}

export default function TourCard({ tour, initialFavorited = false }: TourCardProps) {
  const image = safeImageUrl(tour.coverImage?.url || tour.destination?.heroImageUrl) || "/assets/hero-bg.jpg";
  const hasReviews = (tour.verifiedReviewCount ?? 0) > 0;
  const auth = useAuthSession();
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

  return (
    <article className="tour-card">
      <div className="tour-card-media">
        <Link to={`/tours/${tour.slug}`} aria-label={`Xem chi tiết ${tour.title}`}>
          <img src={image} alt={tour.coverImage?.altText || tour.title} width={640} height={420} loading="lazy" />
        </Link>
        <button
          type="button"
          className={`tour-card-fav-btn ${favorited ? "is-favorited" : ""}`}
          aria-pressed={favorited}
          aria-label={favorited ? `Bỏ yêu thích ${tour.title}` : `Lưu yêu thích ${tour.title}`}
          disabled={favMut.isPending}
          onClick={handleToggleFavorite}
        >
          <Heart size={16} fill={favorited ? "currentColor" : "none"} aria-hidden="true" />
        </button>
      </div>

      <div className="tour-card-body" style={{ display: "flex", flexDirection: "column", flex: 1 }}>
        <div className="tour-card-badges">
          {tour.destination?.name && <span className="tour-badge">{tour.destination.name}</span>}
          <span className="tour-badge">{tour.durationDays} ngày</span>
          {difficultyLabel && <span className="tour-badge tour-badge-difficulty">{difficultyLabel}</span>}
        </div>

        <Link to={`/tours/${tour.slug}`} className="tour-card-title-link">
          <h3>{tour.title}</h3>
        </Link>
        <p>{tour.summary}</p>

        {tour.nextOpenDeparture && (
          <div className="tour-card-departure">
            <Calendar size={13} style={{ verticalAlign: "-2px", marginRight: 5 }} aria-hidden="true" />
            Khởi hành: <strong>{tour.nextOpenDeparture.startDate}</strong> · còn{" "}
            <strong>{tour.nextOpenDeparture.remainingSeats}</strong> chỗ
          </div>
        )}

        {leadGuide && (
          <div style={{ margin: "0.35rem 0 0.5rem" }}>
            <Link to={`/guides/${leadGuide.slug}`} className="tour-badge tour-badge-guide">
              <UserCheck size={13} aria-hidden="true" />
              <span>HDV: {leadGuide.fullName}</span>
            </Link>
          </div>
        )}

        <div className="tour-meta" style={{ marginBottom: "0.55rem" }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem", fontSize: "0.85rem" }}>
            <Star size={14} aria-hidden="true" />
            {hasReviews ? `${tour.verifiedRatingAvg}★ (${tour.verifiedReviewCount})` : "Chưa có đánh giá"}
          </span>
        </div>

        <div className="tour-card-footer">
          <strong style={{ color: "var(--ht-botanical)", fontSize: "1.1rem" }}>
            {formatVnd(tour.basePriceVnd)}
          </strong>
          <Link to={`/tours/${tour.slug}`} className="tour-card-detail-link">
            Xem chi tiết
          </Link>
        </div>
      </div>
    </article>
  );
}
