import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Award, CheckCircle2, Globe, MapPin, ShieldCheck, Star } from "lucide-react";
import { useAuthSession } from "../../../services/api/queryKeys";
import { fetchGuideProfile } from "../../../services/api/guidesApi";
import QueryState from "../../../components/ui/QueryState";
import { formatVnd } from "../../../utils/format";
import { safeImageUrl } from "../../../utils/safeImageUrl";
import "../guides.css";
import "../guide-profile.css";

export default function GuideProfilePage() {
  const { slug = "" } = useParams();
  const auth = useAuthSession();
  const query = useQuery({
    queryKey: ["private", auth.data?.id ?? "guest", "guide-profile", slug],
    queryFn: ({ signal }) => fetchGuideProfile(slug, signal),
    enabled: Boolean(slug),
  });

  if (query.isLoading) {
    return (
      <main className="content page">
        <div className="state" aria-live="polite">
          Đang tải hồ sơ hướng dẫn viên…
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

  const guide = query.data;
  const heroSrc = safeImageUrl(guide.coverImageUrl || guide.avatarUrl);
  const portraitSrc = safeImageUrl(guide.avatarUrl);
  const showPortrait = Boolean(guide.coverImageUrl && portraitSrc && portraitSrc !== heroSrc);
  const hasReviews = (guide.reviewCount ?? 0) > 0 && guide.ratingAvg != null;

  return (
    <main className="guide-story-page">
      <section className={`guide-story-hero ${showPortrait ? "with-portrait" : "without-portrait"}`} aria-label={`Hồ sơ ${guide.fullName}`}>
        {heroSrc && <img src={heroSrc} alt={`Hồ sơ ${guide.fullName}`} className="guide-story-cover" fetchPriority="high" />}
        <div className="guide-story-shade" aria-hidden="true" />
        <div className="guide-story-topline">
          <Link to="/guides">← Đội ngũ dẫn đoàn</Link>
          <span>HEALING TOURISM / NGƯỜI ĐỒNG HÀNH</span>
          {guide.canEdit && <Link className="guide-edit-link" to="/guides/me">Chỉnh sửa hồ sơ</Link>}
        </div>
        <div className="guide-story-wordmark" aria-hidden="true">{guide.fullName}</div>
        {showPortrait && <img src={portraitSrc} alt={`Chân dung ${guide.fullName}`} className="guide-story-portrait" decoding="async" />}
        <div className="guide-story-caption"><span>{guide.operatingRegions.join(' · ') || 'Hành trình cùng thiên nhiên'}</span><span>KHÁM PHÁ CÂU CHUYỆN ↓</span></div>
      </section>
      <div className="guide-story-content">
        <section className="guide-identity-panel" aria-label="Thông tin hướng dẫn viên">
          <div className="guide-identity-name"><p className="eyebrow">Người đồng hành cùng bạn</p><h1>{guide.fullName}</h1><p>{guide.title || 'Hướng dẫn viên'}</p>
            {guide.verificationStatus === 'VERIFIED' && <span className="guide-verified-badge"><CheckCircle2 size={14} aria-hidden="true" /> Hồ sơ đã xác minh</span>}
          </div>
          <div className="guide-identity-stats">
            {guide.experienceYears != null && <div><Award size={20} aria-hidden="true" /><strong>{guide.experienceYears}</strong><span>Năm kinh nghiệm</span></div>}
            {guide.completedTripsCount != null && <div><MapPin size={20} aria-hidden="true" /><strong>{guide.completedTripsCount}</strong><span>Chuyến đã dẫn</span></div>}
            <div><Star size={20} aria-hidden="true" /><strong>{hasReviews ? guide.ratingAvg : '—'}</strong><span>{hasReviews ? `${guide.reviewCount} đánh giá` : 'Chưa có đánh giá'}</span></div>
          </div>
        </section>
      <div className="detail-meta-grid">
        <section className="detail-box">
          <h2>Giới thiệu</h2>
          <p style={{ lineHeight: 1.7, color: "var(--ht-ink-body)", whiteSpace: "pre-wrap" }}>
            {guide.bio || guide.shortBio || "Chưa có mô tả chi tiết."}
          </p>
        </section>

        <section className="detail-box">
          <h2>Khu vực, Ngôn ngữ &amp; Kỹ năng</h2>
          {guide.operatingRegions.length > 0 && (
            <p style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
              <MapPin size={15} aria-hidden="true" />
              <strong>Khu vực:</strong> {guide.operatingRegions.join(", ")}
            </p>
          )}
          {guide.languages.length > 0 && (
            <p style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
              <Globe size={15} aria-hidden="true" />
              <strong>Ngôn ngữ:</strong> {guide.languages.join(", ")}
            </p>
          )}
          {guide.specialties.length > 0 && (
            <div>
              <strong>Chuyên môn:</strong>
              <div className="guide-chips">
                {guide.specialties.map((s) => (
                  <span key={s} className="guide-chip">{s}</span>
                ))}
              </div>
            </div>
          )}
          {guide.skills && guide.skills.length > 0 && (
            <div>
              <strong>Kỹ năng nổi bật:</strong>
              <div className="guide-chips">
                {guide.skills.map((skill) => (
                  <span key={skill} className="guide-chip">{skill}</span>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Public Certifications */}
      {guide.certifications && guide.certifications.length > 0 && (
        <section className="detail-section" aria-label="Chứng chỉ công khai">
          <h2>Chứng chỉ chuyên môn</h2>
          <div className="detail-meta-grid">
            {guide.certifications.map((cert, idx) => (
              <article key={cert.id || `${cert.name}-${idx}`} className="detail-box">
                <h3 style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                  <ShieldCheck size={16} aria-hidden="true" />
                  {cert.name}
                </h3>
                {cert.issuer && <p style={{ margin: "0.25rem 0", color: "var(--ht-ink-body)" }}>Đơn vị cấp: {cert.issuer}</p>}
                {cert.issuedYear && <small style={{ color: "var(--ht-ink-muted)" }}>Năm cấp: {cert.issuedYear}</small>}
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Gallery */}
      {guide.galleryUrls && guide.galleryUrls.length > 0 && (
        <section className="detail-section" aria-label="Hình ảnh hoạt động">
          <h2>Hình ảnh hành trình</h2>
          <div className="tour-gallery">
            {guide.galleryUrls
              .map((url) => safeImageUrl(url))
              .filter(Boolean)
              .map((url, idx) => (
                <a key={`${url}-${idx}`} href={url} target="_blank" rel="noreferrer">
                  <img src={url} alt={`${guide.fullName} - ảnh ${idx + 1}`} width={320} height={210} loading="lazy" />
                </a>
              ))}
          </div>
        </section>
      )}

      {/* Upcoming Tours */}
      <section className="detail-section" aria-label="Lịch trình sắp dẫn">
        <h2>Hành trình sắp dẫn</h2>
        {guide.upcomingTours && guide.upcomingTours.length > 0 ? (
          <div className="detail-meta-grid">
            {guide.upcomingTours.map((t) => (
              <article key={`${t.id}-${t.startDate || ""}`} className="detail-box">
                <h3>
                  <Link to={`/tours/${t.slug}`} style={{ color: "var(--ht-pine-900)" }}>
                    {t.title}
                  </Link>
                </h3>
                {t.destinationName && <p style={{ margin: "0.2rem 0", color: "var(--ht-ink-muted)" }}>{t.destinationName}</p>}
                {t.startDate && <p style={{ margin: "0.2rem 0" }}>Khởi hành: <strong>{t.startDate}</strong></p>}
                {t.basePriceVnd != null && <strong style={{ color: "var(--ht-botanical)" }}>{formatVnd(t.basePriceVnd)}</strong>}
              </article>
            ))}
          </div>
        ) : (
          <p style={{ color: "var(--ht-ink-muted)" }}>Hiện chưa có lịch khởi hành sắp tới.</p>
        )}
      </section>

      {/* Completed Tours */}
      {guide.completedTours && guide.completedTours.length > 0 && (
        <section className="detail-section" aria-label="Hành trình đã hoàn thành">
          <h2>Hành trình đã dẫn</h2>
          <div className="detail-meta-grid">
            {guide.completedTours.map((t) => (
              <article key={`${t.id}-${t.startDate || ""}`} className="detail-box">
                <h3>
                  <Link to={`/tours/${t.slug}`} style={{ color: "var(--ht-pine-900)" }}>
                    {t.title}
                  </Link>
                </h3>
                {t.destinationName && <p style={{ margin: "0.2rem 0", color: "var(--ht-ink-muted)" }}>{t.destinationName}</p>}
                {t.startDate && <small style={{ color: "var(--ht-ink-muted)" }}>Ngày: {t.startDate}</small>}
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Verified Reviews */}
      <section className="detail-section" aria-label="Đánh giá từ khách hàng">
        <h2>Đánh giá từ khách đã tham gia</h2>
        {guide.reviews && guide.reviews.length > 0 ? (
          <div className="itinerary-list">
            {guide.reviews.map((rev) => (
              <article key={rev.id} className="detail-box">
                <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                  <strong>{rev.authorName || "Khách hàng xác minh"}</strong>
                  <span>{rev.rating}★</span>
                </div>
                <p style={{ margin: "0.4rem 0", color: "var(--ht-ink-body)" }}>{rev.comment}</p>
                {rev.tourTitle && rev.tourSlug && (
                  <small>
                    Tour: <Link to={`/tours/${rev.tourSlug}`}>{rev.tourTitle}</Link>
                  </small>
                )}
              </article>
            ))}
          </div>
        ) : (
          <p style={{ color: "var(--ht-ink-muted)" }}>Chưa có đánh giá nào cho hướng dẫn viên này.</p>
        )}
      </section>
      </div>
    </main>
  );
}
