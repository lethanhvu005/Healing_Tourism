import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Award, CheckCircle2, ArrowUpRight, Globe, MapPin, PenSquare, Star } from "lucide-react";
import { fetchGuides } from "../../../services/api/guidesApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import { safeImageUrl } from "../../../utils/safeImageUrl";

import "../../catalog/styles/catalog.css";
import "../guides.css";
import "../../catalog/styles/explore.css";
import { useState } from "react";

const examples = [
 ['Minh Quân','Rừng ven biển','Đà Nẵng','Dọc sườn Sơn Trà, Quân thường dừng ở những khoảng rừng thưa để cả nhóm nhận ra đường bờ biển vừa đi qua.','Đi bộ nhẹ, chụp phong cảnh'],
 ['Hà My','Chèo SUP','Đà Lạt','My thích bắt đầu buổi sáng ở một góc hồ lặng gió. Trước khi ra mặt nước, cả nhóm tập giữ thăng bằng và cách lên ván từ sát bờ.','Người mới chèo, nhóm nhỏ'],
 ['Đức Sơn','Thiền hành','Quảng Ninh','Trên đường lên Yên Tử, Sơn dành một chặng ngắn để cả đoàn đi trong im lặng, nghe tiếng lá trúc và tìm nhịp thở của mình.','Đi chậm, nghỉ nhiều chặng'],
 ['Thu An','Sinh thái rừng','Ninh Bình','An mang theo sổ tay để cùng khách nhận diện hình dạng lá, dấu chân và những vệt rêu trên thân cây dọc đường mòn Cúc Phương.','Gia đình, người yêu thiên nhiên'],
 ['Hoàng Nam','Trekking','Lâm Đồng','Nam hướng dẫn cách chia đồ trong ba lô, giữ nhịp ở những đoạn dốc và chọn chỗ nghỉ trên đồi cỏ Tà Năng.','Đi bộ đường dài, cắm trại'],
 ['Ngọc Diệp','Văn hóa bản địa','Bắc Kạn','Diệp nối chuyến đi thuyền trên hồ Ba Bể với một buổi ghé nhà sàn, trò chuyện về món ăn và nếp sống ven hồ.','Du lịch cộng đồng, khám phá ẩm thực']
];

function SampleDirectory() {
  const [area, setArea] = useState("");
  return (
    <section>
      <div className="explore-tabs" role="group" aria-label="Khu vực minh họa">
        {["", ...new Set(examples.map(person => person[2]))].map(place =>
          <button key={place} aria-pressed={area === place} onClick={() => setArea(place)}>{place || "Tất cả"}</button>)}
      </div>
      <p className="crew-note">Hồ sơ minh họa · Chưa có hướng dẫn viên công khai. Các chân dung do AI tạo.</p>
      <div className="crew-grid">
        {examples.map(([name, skill, place, bio, audience], i) => (!area || area === place) &&
          <details key={name} className="crew-person">
            <summary>
              <div className="crew-face" style={{backgroundPosition: ((i % 3) * 50) + "% " + (i > 2 ? 100 : 0) + "%"}}>
                <span><MapPin size={15}/>{place}</span>
              </div>
              <span className="crew-name">{name}<ArrowUpRight/></span>
              <span>{skill} · Minh họa</span>
            </summary>
            <p>{bio}</p>
            <p><strong>Phù hợp với</strong> {audience.toLowerCase()}.</p>
          </details>)}
      </div>
    </section>
  );
}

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
  const showExamples = query.isSuccess && query.data.meta.totalItems === 0 && page === 1 &&
    !(q || region || specialty || language || minRating || activeOnly);
  const totalGuides = query.data?.meta.totalItems;
  const guideSelfCta = auth.data ? "/guides/me" : "/login?next=/guides/me";

  return (
    <main className="content page catalog-page crew-page">
      <header className="explore-heading">
        <h1>Gặp <em>người dẫn đường</em></h1>
        <Link to={guideSelfCta}><PenSquare size={17}/> {auth.data ? "Hồ sơ hướng dẫn của bạn" : "Tạo hồ sơ hướng dẫn"}</Link>
      </header>
      {showExamples ? <SampleDirectory/> : <>
      <div className="crew-note" role="status">{query.isLoading ? "Đang tải…" : totalGuides != null ? totalGuides + " hướng dẫn viên phù hợp" : ""}</div>
        <form
          className="crew-filters"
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
              <option value="Đà Nẵng">Đà Nẵng</option>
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
          <div className="crew-grid" aria-busy="true" aria-label="Đang tải danh sách hướng dẫn viên">
            {Array.from({ length: 6 }, (_, i) => <div key={i} className="catalog-skeleton guide-skeleton" />)}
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
            <div className="crew-grid">
              {items.map((guide, index) => {
                const avatarSrc = safeImageUrl(guide.avatarUrl) || safeImageUrl(guide.coverImageUrl);
                const hasReviews = (guide.reviewCount ?? 0) > 0 && guide.ratingAvg != null;
                return (
                  <article key={guide.id} className="crew-person">
                    <Link to={"/guides/" + guide.slug}>
                      <div className="crew-face">
                        {avatarSrc ? <img src={avatarSrc} alt="" decoding="async" loading={index < 3 ? "eager" : "lazy"}
                          onError={event => { event.currentTarget.hidden = true; }} /> : null}
                        <b aria-hidden="true">{guide.fullName.slice(0, 2).toUpperCase()}</b>
                        {!!guide.operatingRegions.length && <span><MapPin size={15}/>{guide.operatingRegions.join(", ")}</span>}
                      </div>
                      <h2 className="crew-name">{guide.fullName}<ArrowUpRight/></h2>
                    </Link>
                    {guide.verificationStatus === "VERIFIED" && <span className="guide-verified-badge"><CheckCircle2 size={14}/> Đã xác minh</span>}
                    {guide.title && <strong>{guide.title}</strong>}
                    {!!guide.specialties.length && <p>{guide.specialties.join(" · ")}</p>}
                    {guide.shortBio && <p>{guide.shortBio}</p>}
                    {!!guide.languages.length && <p><Globe size={14}/> {guide.languages.join(", ")}</p>}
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
      </>}
    </main>
  );
}
