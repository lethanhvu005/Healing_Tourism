import { TourReviews } from '../../content/CustomerContent';
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addFavorite } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { fetchTour, fetchRelatedTours } from "../../../services/api/catalogApi";
import { fetchDepartureGuides } from "../../../services/api/guidesApi";
import TourCard from '../components/TourCard';
import { formatVnd } from "../../../utils/format";
import QueryState from "../../../components/ui/QueryState";
import { safeImageUrl } from '../../../utils/safeImageUrl';

export default function TourDetails() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [favMsg, setFavMsg] = useState("");
  const [departure, setDeparture] = useState('');
  const [packageId, setPackageId] = useState('');
  useEffect(() => { setDeparture(''); setPackageId(''); setFavMsg(''); }, [slug]);
  const meQuery = useAuthSession();
  const query = useQuery({
    queryKey: ["tour", slug],
    queryFn: ({ signal }) => fetchTour(slug, signal),
    enabled: Boolean(slug),
  });
  const related = useQuery({ queryKey: ['related-tours', slug], queryFn: ({ signal }) => fetchRelatedTours(slug, signal), enabled: Boolean(slug) });

  const resolvedDepId =
    departure ||
    query.data?.nextOpenDeparture?.id ||
    query.data?.nextOpenDeparture?.departureId ||
    query.data?.departures?.[0]?.departureId ||
    "";

  const selectedDepartureObj = query.data?.departures?.find((d) => d.departureId === resolvedDepId);
  const inlineGuides = selectedDepartureObj?.assignedGuides;

  const departureGuidesQuery = useQuery({
    queryKey: ["departure-guides", resolvedDepId],
    queryFn: ({ signal }) => fetchDepartureGuides(resolvedDepId, signal),
    enabled: Boolean(resolvedDepId) && inlineGuides === undefined,
    retry: false,
  });

  const activeGuides = inlineGuides ?? departureGuidesQuery.data ?? [];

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
  const depId = departure || tour.nextOpenDeparture?.id || tour.nextOpenDeparture?.departureId || "";
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Ho_Chi_Minh' }).format(new Date());
  const openDepartures = tour.departures?.filter(d => d.status === 'OPEN' && d.startDate > today && d.remainingSeats > 0 && (!d.bookingCutoffAt || Date.parse(d.bookingCutoffAt) > Date.now())) || [];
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
      </p>
      <h1>{tour.title}</h1>
      <p className="lead">{tour.description || tour.summary}</p>
      <div className="detail-meta-grid">
        <section className="detail-box"><h2>Đơn vị tổ chức</h2><p>{tour.partner?.companyName || 'Chưa cập nhật'}</p>
          <p>{tour.partner?.verificationStatus === 'VERIFIED' ? 'Nhà cung cấp đã xác minh' : 'Chưa xác minh'}</p>
          <p>Quy mô đoàn: tối đa {tour.max_group_size} khách</p></section>
        <section className="detail-box"><h2>Điểm đón và trả</h2><p>{tour.departure_city}</p><p>Đón: {tour.pickup_point}</p><p>Trả: {tour.dropoff_point}</p>
          {tour.destination.isVerifiedSafe && <Link to={`/destinations/${tour.destination.slug}`}>Xem điểm đến đã xác minh</Link>}</section>
      </div>
      {Boolean(tour.images?.length) && <section className="tour-gallery" aria-label="Hình ảnh hành trình">
        {tour.images?.filter(img => safeImageUrl(img.url)).map(img => <a key={img.id} href={safeImageUrl(img.url)} target="_blank" rel="noreferrer" aria-label={`Xem ảnh: ${img.altText || tour.title}`}><img src={safeImageUrl(img.url)} alt={img.altText || tour.title} width={640} height={420} loading="lazy" /></a>)}
      </section>}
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
        <div className="filter-field"><label htmlFor="detail-departure">Chọn lịch khởi hành</label>
          <select id="detail-departure" value={depId} onChange={e => setDeparture(e.target.value)}>
            {!openDepartures.length && <option value="">Chưa có lịch còn chỗ</option>}
            {openDepartures.map(d => <option key={d.departureId} value={d.departureId}>{d.startDate} — còn {d.remainingSeats} chỗ</option>)}
          </select></div>
        <div className="filter-field"><label htmlFor="detail-package">Chọn gói dịch vụ</label>
          <select id="detail-package" value={packageId} onChange={e => setPackageId(e.target.value)}><option value="">Gói tiêu chuẩn</option>
            {tour.packages?.filter(p => p.is_active).map(p => <option key={p.id} value={p.id}>{p.name} — {formatVnd(p.adultPriceVnd)}/người lớn</option>)}
          </select></div>
        {depId && (
          <button
            type="button"
            className="primary-button"
            disabled={!safetyReady}
            onClick={() => navigate(`/checkout?tour=${encodeURIComponent(tour.slug)}&departureId=${encodeURIComponent(depId)}&packageId=${encodeURIComponent(packageId)}`)}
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
      <p>Chỗ trống được kiểm tra lại khi đặt. Nhập hành khách tại bước tiếp theo để nhận báo giá và giữ chỗ.</p>
      <section className="detail-box" aria-label="Người dẫn đoàn" style={{ margin: "1.25rem 0" }}>
        <h2>Người dẫn đoàn {selectedDepartureObj ? `(Lịch ${selectedDepartureObj.startDate})` : ""}</h2>
        {departureGuidesQuery.isLoading && inlineGuides === undefined ? (
          <p role="status">Đang tải thông tin người dẫn đoàn…</p>
        ) : activeGuides.length > 0 ? (
          <div className="detail-meta-grid" style={{ margin: "0.75rem 0 0" }}>
            {activeGuides.map((g) => (
              <article key={g.assignmentId || g.id} style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
                {safeImageUrl(g.avatarUrl) ? (
                  <img
                    src={safeImageUrl(g.avatarUrl)}
                    alt={g.fullName}
                    width={52}
                    height={52}
                    style={{ width: 52, height: 52, borderRadius: "50%", objectFit: "cover", flexShrink: 0 }}
                    loading="lazy"
                  />
                ) : (
                  <span className="ht-user-avatar" style={{ width: 52, height: 52 }} aria-hidden="true">
                    {g.fullName.slice(0, 2).toUpperCase()}
                  </span>
                )}
                <div>
                  <strong>
                    <Link to={`/guides/${g.slug}`} style={{ color: "var(--ht-pine-900)" }}>
                      {g.fullName}
                    </Link>
                  </strong>
                  {g.title && <p style={{ margin: "0.15rem 0", fontSize: "0.86rem", color: "var(--ht-ink-muted)" }}>{g.title}</p>}
                  <p style={{ margin: 0, fontSize: "0.82rem", color: "var(--ht-ink-body)" }}>
                    {g.role === "LEAD"
                      ? "Trưởng đoàn"
                      : g.role === "PRIMARY"
                        ? "Hướng dẫn viên chính"
                        : g.role === "ASSISTANT"
                          ? "Hướng dẫn viên hỗ trợ"
                          : g.role || "Hướng dẫn viên"}
                    {g.experienceYears != null ? ` · ${g.experienceYears} năm kinh nghiệm` : ""}
                    {g.verificationStatus === "VERIFIED" || g.isVerified ? " · Đã xác minh" : ""}
                  </p>
                  {g.specialties && g.specialties.length > 0 && (
                    <p style={{ margin: "0.2rem 0 0", fontSize: "0.78rem", color: "var(--ht-ink-muted)" }}>
                      Chuyên môn: {g.specialties.join(", ")}
                    </p>
                  )}
                </div>
              </article>
            ))}
          </div>
        ) : (
          <p style={{ color: "var(--ht-ink-muted)", margin: 0 }}>Người dẫn đoàn đang được cập nhật</p>
        )}
      </section>
      <section className="detail-meta-grid" aria-label="Dịch vụ và gói tour">
        <div className="detail-box"><h2>Dịch vụ bao gồm</h2>{tour.inclusions?.length ? <ul>{tour.inclusions.map((item, i) => <li key={i}>{item}</li>)}</ul> : <p>Chưa cập nhật.</p>}</div>
        <div className="detail-box"><h2>Không bao gồm</h2>{tour.exclusions?.length ? <ul>{tour.exclusions.map((item, i) => <li key={i}>{item}</li>)}</ul> : <p>Chưa cập nhật.</p>}</div>
        {tour.packages?.filter(p => p.is_active).map(p => <div className="detail-box" key={p.id}><h2>{p.name}</h2>
          <p>Người lớn: {formatVnd(p.adultPriceVnd)} · Trẻ em: {formatVnd(p.childPriceVnd)}</p><p>{p.conditions}</p>
          <p>Nhóm {p.min_party_size}–{p.max_party_size} khách · từ {p.min_age} tuổi</p><ul>{p.benefits?.map((item, i) => <li key={i}>{item}</li>)}</ul></div>)}
      </section>
      <section className="detail-meta-grid" aria-label="Thông tin an toàn và chính sách">
        <div className="detail-box">
          <h2>Điều kiện tham gia & An toàn</h2>
          <p>
            Độ tuổi phù hợp: {tour.min_age ?? "Chưa cập nhật"} – {tour.max_age ?? "Chưa cập nhật"} tuổi · Mức vận động: {tour.fitness_level || "Chưa cập nhật"}
          </p>
          <p>{tour.child_policy}</p><p>{tour.safetyRequirements?.medicalDisclaimer}</p>
          <p>Liên hệ khẩn cấp: {tour.safetyRequirements?.emergencyContact || 'Chưa cập nhật'}</p>
          {tour.safetyRequirements?.weatherAlertActive && <p role="alert">Hành trình đang có cảnh báo thời tiết.</p>}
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
                {day.mealsIncluded && <p>Bữa ăn: {day.mealsIncluded}</p>}
                {day.accommodationInfo && <p>Lưu trú: {day.accommodationInfo}</p>}
              </article>
            ))}
          </div>
        </section>
      )}
      <TourReviews slug={tour.slug} />
      <section className="detail-section"><h2>Hành trình cùng điểm đến</h2>
        {related.isLoading && <p role="status">Đang tải hành trình liên quan…</p>}
        <QueryState error={related.error} empty={related.data?.length === 0} onRetry={() => void related.refetch()} />
        <div className="tour-grid">{related.data?.map(t => <TourCard key={t.id} tour={t} />)}</div>
      </section>
    </main>
  );
}
