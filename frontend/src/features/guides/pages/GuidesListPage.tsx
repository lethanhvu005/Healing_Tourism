import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Award, CheckCircle2, Compass, Globe, MapPin, PenSquare, Star } from "lucide-react";
import { fetchGuides } from "../../../services/api/guidesApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import { safeImageUrl } from "../../../utils/safeImageUrl";
import "../guides.css";

export default function GuidesListPage() {
  const [params, setParams] = useSearchParams();
  const auth = useAuthSession();
  const q = params.get("q") || "";
  const region = params.get("region") || "";
  const specialty = params.get("specialty") || "";
  const language = params.get("language") || "";
  const minRating = params.get("minRating") || "";
  const activeOnly = params.get("activeOnly") || "";
  const page = Math.max(1, Number(params.get("page") || "1") || 1);

  const query = useQuery({
    queryKey: ["guides", { q, region, specialty, language, minRating, activeOnly, page }],
    queryFn: ({ signal }) =>
      fetchGuides({ q, region, specialty, language, minRating, activeOnly, page, pageSize: 12 }, signal),
  });

  const updateParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next);
  };

  const items = query.data?.items || [];
  const featuredGuide = items.find((g) => safeImageUrl(g.coverImageUrl)) || items.find((g) => safeImageUrl(g.avatarUrl)) || items[0];
  const heroBg = safeImageUrl(featuredGuide?.coverImageUrl || featuredGuide?.avatarUrl) || "/assets/guides-hero-group-demo.jpg";
  const totalGuides = query.data?.meta.totalItems ?? items.length;
  const totalTrips = items.reduce((sum, g) => sum + (g.completedTripsCount ?? 0), 0);
  const guideSelfCta = auth.data ? "/guides/me" : "/login?next=/guides/me";

  return (
    <div className="guides-page-shell">
      {/* SINGLE FULL-BLEED EDITORIAL HERO SHOWCASE */}
      <section className="guides-editorial-hero" aria-label="Giới thiệu đội ngũ hướng dẫn viên Healing Tourism">
        <img
          src={heroBg}
          alt={featuredGuide ? `Hành trình cùng ${featuredGuide.fullName}` : "Đội ngũ hướng dẫn viên Healing Tourism"}
          className="guides-hero-bg"
        />
        <div className="guides-hero-scrim" aria-hidden="true" />

        <div className="guides-hero-stage">
          <div className="guides-hero-top">
            <span className="ht-eyebrow-pill ht-eyebrow-dark">
              <span className="ht-eyebrow-dot" />
              Đội ngũ dẫn đoàn Healing Tourism
            </span>
            <p className="guides-hero-quote">
              Những cung đường thiên nhiên luôn chờ một người dẫn lối thấu hiểu.
            </p>
          </div>

          <div className="guides-hero-display" aria-hidden="true">
            <p className="guides-display-top">DẪN LỐI</p>
            <p className="guides-display-bottom">VƯỢT GIỚI HẠN</p>
          </div>
        </div>

        <div className="guides-hero-strip">
          <div className="guides-strip-left">
            <p>
              Vững bước giữa đại ngàn cùng người dẫn đoàn am hiểu địa hình &amp; sơ cứu an toàn.
            </p>
            <Link to="/tours" className="guides-strip-link">
              Khám phá tour có HDV →
            </Link>
          </div>

          <div className="guides-strip-center">
            <h2>Cẩm nang &amp; Đội ngũ dẫn đoàn</h2>
            <p>
              Kết nối trực tiếp với hướng dẫn viên bản địa, xem chứng chỉ công khai và kinh nghiệm thực tế trước mỗi hành trình.
            </p>
            <div className="guides-avatar-stack-row">
              {items.length > 0 && (
                <div className="guides-avatar-stack" aria-hidden="true">
                  {items.slice(0, 4).map((g) => {
                    const src = safeImageUrl(g.avatarUrl);
                    return src ? (
                      <img key={g.id} src={src} alt="" className="guides-avatar-stack-item" width={38} height={38} />
                    ) : (
                      <span key={g.id} className="guides-avatar-stack-item">
                        {g.fullName.slice(0, 2).toUpperCase()}
                      </span>
                    );
                  })}
                </div>
              )}
              <div className="guides-strip-metrics">
                <strong>
                  {totalGuides} hướng dẫn viên
                  {totalTrips > 0 ? ` · ${totalTrips}+ chuyến đã dẫn` : ""}
                </strong>
                <span>Dữ liệu xác thực trực tiếp từ hệ thống</span>
              </div>
            </div>
          </div>

          <div className="guides-strip-right">
            <div className="guides-seal-badge" aria-hidden="true">
              <Compass size={20} />
              <span>KHÁM PHÁ HÀNH TRÌNH</span>
            </div>
            <Link to={guideSelfCta} className="guides-cta-btn">
              <PenSquare size={16} aria-hidden="true" />
              <span>Đăng ảnh &amp; Hướng dẫn của bạn</span>
            </Link>
          </div>
        </div>
      </section>

      {/* FILTERABLE DIRECTORY */}
      <main className="content page">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Danh bạ hướng dẫn viên</p>
            <h1>Hướng dẫn viên Healing Tourism</h1>
          </div>
        </div>

        <form
          className="filter-panel"
          onSubmit={(e) => {
            e.preventDefault();
            const fd = new FormData(e.currentTarget);
            updateParam("q", (fd.get("q")?.toString() || "").trim());
          }}
        >
          <div className="filter-field">
            <label htmlFor="guide-q">Tìm theo tên hoặc kỹ năng</label>
            <input key={q} id="guide-q" name="q" defaultValue={q} placeholder="Tên hướng dẫn viên..." />
          </div>
          <div className="filter-field">
            <label htmlFor="guide-region">Khu vực hoạt động</label>
            <select id="guide-region" value={region} onChange={(e) => updateParam("region", e.target.value)}>
              <option value="">Tất cả khu vực</option>
              <option value="Lâm Đồng">Lâm Đồng / Đà Lạt</option>
              <option value="Lào Cai">Lào Cai / Sa Pa</option>
              <option value="Quảng Bình">Quảng Bình</option>
              <option value="Ninh Bình">Ninh Bình</option>
              <option value="Khánh Hòa">Khánh Hòa</option>
              <option value="Thừa Thiên Huế">Thừa Thiên Huế</option>
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="guide-specialty">Chuyên môn</label>
            <select id="guide-specialty" value={specialty} onChange={(e) => updateParam("specialty", e.target.value)}>
              <option value="">Tất cả chuyên môn</option>
              <option value="Tắm rừng">Tắm rừng</option>
              <option value="Thiền & Chánh niệm">Thiền &amp; Chánh niệm</option>
              <option value="Trekking">Trekking</option>
              <option value="Sinh thái">Sinh thái &amp; Thảo mộc</option>
              <option value="Sơ cứu thiên nhiên">Sơ cứu thiên nhiên</option>
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="guide-lang">Ngôn ngữ</label>
            <select id="guide-lang" value={language} onChange={(e) => updateParam("language", e.target.value)}>
              <option value="">Tất cả ngôn ngữ</option>
              <option value="Tiếng Việt">Tiếng Việt</option>
              <option value="Tiếng Anh">Tiếng Anh</option>
              <option value="Tiếng Pháp">Tiếng Pháp</option>
              <option value="Tiếng Nhật">Tiếng Nhật</option>
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="guide-rating">Đánh giá tối thiểu</label>
            <select id="guide-rating" value={minRating} onChange={(e) => updateParam("minRating", e.target.value)}>
              <option value="">Tất cả đánh giá</option>
              <option value="4">Từ 4★</option>
              <option value="4.5">Từ 4.5★</option>
            </select>
          </div>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={activeOnly === "true"}
              onChange={(e) => updateParam("activeOnly", e.target.checked ? "true" : "")}
            />
            Đang hoạt động
          </label>
          <div className="filter-actions">
            <button type="submit" className="primary-button">
              Lọc
            </button>
            <button type="button" className="secondary-button" onClick={() => setParams({})}>
              Đặt lại
            </button>
          </div>
        </form>

        {query.isLoading && (
          <div className="state" aria-live="polite">
            Đang tải danh sách hướng dẫn viên…
          </div>
        )}

        <QueryState
          error={query.error as Error | null}
          empty={!query.isLoading && !query.error && items.length === 0}
          onRetry={() => void query.refetch()}
          onReset={() => setParams({})}
        />

        {items.length > 0 && (
          <>
            <div className="guides-grid">
              {items.map((guide) => {
                const avatarSrc = safeImageUrl(guide.avatarUrl);
                const hasReviews = (guide.reviewCount ?? 0) > 0 && guide.ratingAvg != null;
                return (
                  <article key={guide.id} className="guide-card">
                    <div className="guide-card-head">
                      {avatarSrc ? (
                        <img src={avatarSrc} alt={guide.fullName} className="guide-avatar" width={64} height={64} loading="lazy" />
                      ) : (
                        <span className="guide-avatar" aria-hidden="true">
                          {guide.fullName.slice(0, 2).toUpperCase()}
                        </span>
                      )}
                      <div>
                        <h2 style={{ margin: "0 0 0.2rem", fontSize: "1.1rem", color: "var(--ht-pine-900)" }}>
                          <Link to={`/guides/${guide.slug}`} style={{ color: "inherit", textDecoration: "none" }}>
                            {guide.fullName}
                          </Link>
                        </h2>
                        {guide.title && (
                          <p style={{ margin: "0 0 0.3rem", fontSize: "0.85rem", color: "var(--ht-ink-muted)" }}>
                            {guide.title}
                          </p>
                        )}
                        {guide.verificationStatus === "VERIFIED" && (
                          <span className="guide-verified-badge">
                            <CheckCircle2 size={13} aria-hidden="true" />
                            Đã xác minh
                          </span>
                        )}
                      </div>
                    </div>

                    {guide.shortBio && (
                      <p style={{ margin: "0 0 0.6rem", fontSize: "0.9rem", color: "var(--ht-ink-body)", lineHeight: 1.55 }}>
                        {guide.shortBio}
                      </p>
                    )}

                    {guide.operatingRegions.length > 0 && (
                      <p style={{ margin: "0.2rem 0", fontSize: "0.83rem", color: "var(--ht-ink-muted)", display: "flex", alignItems: "center", gap: "0.35rem" }}>
                        <MapPin size={14} aria-hidden="true" />
                        <span>{guide.operatingRegions.join(", ")}</span>
                      </p>
                    )}

                    {guide.languages.length > 0 && (
                      <p style={{ margin: "0.2rem 0", fontSize: "0.83rem", color: "var(--ht-ink-muted)", display: "flex", alignItems: "center", gap: "0.35rem" }}>
                        <Globe size={14} aria-hidden="true" />
                        <span>{guide.languages.join(", ")}</span>
                      </p>
                    )}

                    {guide.specialties.length > 0 && (
                      <div className="guide-chips">
                        {guide.specialties.slice(0, 4).map((sp) => (
                          <span key={sp} className="guide-chip">
                            {sp}
                          </span>
                        ))}
                      </div>
                    )}

                    <div className="guide-stats-row">
                      {guide.experienceYears != null && (
                        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
                          <Award size={14} aria-hidden="true" />
                          {guide.experienceYears} năm kinh nghiệm
                        </span>
                      )}
                      {guide.completedTripsCount != null && <span>{guide.completedTripsCount} chuyến đã dẫn</span>}
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
                        <Star size={14} aria-hidden="true" />
                        {hasReviews ? `${guide.ratingAvg}★ (${guide.reviewCount})` : "Chưa có đánh giá"}
                      </span>
                    </div>

                    <div style={{ marginTop: "auto" }}>
                      <Link
                        to={`/guides/${guide.slug}`}
                        className="tour-card-detail-link"
                        style={{ width: "100%", justifyContent: "center" }}
                      >
                        Xem hồ sơ
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>

            {query.data && query.data.meta.totalPages > 1 && (
              <nav className="pagination" aria-label="Phân trang hướng dẫn viên">
                <button type="button" disabled={page <= 1} onClick={() => updateParam("page", String(page - 1))}>
                  ← Trang trước
                </button>
                <span>
                  Trang {query.data.meta.page} / {query.data.meta.totalPages}
                </span>
                <button
                  type="button"
                  disabled={page >= query.data.meta.totalPages}
                  onClick={() => updateParam("page", String(page + 1))}
                >
                  Trang sau →
                </button>
              </nav>
            )}
          </>
        )}
      </main>
    </div>
  );
}
