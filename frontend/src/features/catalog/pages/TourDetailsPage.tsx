import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addFavorite } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { fetchTour } from "../../../services/api/catalogApi";
import { formatVnd } from "../../../utils/format";
import QueryState from "../../../components/ui/QueryState";

export default function TourDetails() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [favMsg, setFavMsg] = useState("");
  const meQuery = useAuthSession();
  const query = useQuery({
    queryKey: ["tour", slug],
    queryFn: ({ signal }) => fetchTour(slug, signal),
    enabled: Boolean(slug),
  });

  const favMut = useMutation({
    mutationFn: (tourId: string) => addFavorite(tourId),
    onSuccess: () => {
      setFavMsg("Đã lưu vào danh sách yêu thích.");
      void qc.invalidateQueries({ queryKey: privateQueryKeys.root() });
    },
    onError: (err: Error) => setFavMsg(err.message),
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
  const depId = tour.nextOpenDeparture?.id || tour.nextOpenDeparture?.departureId || "";
  const safetyReady = Boolean(tour.safetyRequirements?.verifiedOrganizer && !tour.safetyRequirements?.weatherAlertActive);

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
        <span>· {hasReviews ? `${tour.verifiedRatingAvg}★ (${tour.verifiedReviewCount} đánh giá)` : "Chưa có đánh giá"}</span>
      </div>
      {tour.nextOpenDeparture && (
        <div className="availability">
          Khởi hành gần nhất: {tour.nextOpenDeparture.startDate} · còn {tour.nextOpenDeparture.remainingSeats} chỗ
        </div>
      )}
      <div className="detail-actions">
        {depId && (
          <button
            type="button"
            className="primary-button"
            disabled={!safetyReady}
            onClick={() => navigate(`/checkout?tour=${encodeURIComponent(tour.slug)}&departureId=${encodeURIComponent(depId)}`)}
          >
            Đặt chỗ giữ vé (15 phút)
          </button>
        )}
        {meQuery.data && (
          <button type="button" className="secondary-button" onClick={() => favMut.mutate(tour.id)}>
            Lưu yêu thích
          </button>
        )}
        {favMsg && <span aria-live="polite">{favMsg}</span>}
      </div>
      {!safetyReady && <p role="status">Chưa mở đặt chỗ: hồ sơ an toàn cần được xác minh hoặc hành trình đang có cảnh báo.</p>}
      <section className="detail-meta-grid" aria-label="Thông tin an toàn và chính sách">
        <div className="detail-box">
          <h2>Điều kiện tham gia & An toàn</h2>
          <p>
            Độ tuổi phù hợp: {tour.min_age ?? "Chưa cập nhật"} – {tour.max_age ?? "Chưa cập nhật"} tuổi · Mức vận động: {tour.fitness_level || "Chưa cập nhật"}
          </p>
          {tour.safetyRequirements && (
            <p>
              Tỷ lệ giám sát: {tour.safetyRequirements.supervisorRatio || "Chưa cập nhật"} ·{" "}
              {tour.safetyRequirements.insuranceIncluded && safetyReady ? "Đã bao gồm bảo hiểm theo hồ sơ được xác nhận" : "Chưa có xác nhận bảo hiểm"}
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
