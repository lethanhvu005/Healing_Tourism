import { type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Compass, MapPin, MessageSquare, Search, UserCheck } from "lucide-react";
import { fetchGlobalSearch } from "../../../services/api/searchApi";
import QueryState from "../../../components/ui/QueryState";
import TourCard from "../../catalog/components/TourCard";
import { safeImageUrl } from "../../../utils/safeImageUrl";

export default function SearchResultsPage() {
  const [params, setParams] = useSearchParams();
  const q = (params.get("q") || "").trim();

  const query = useQuery({
    queryKey: ["global-search", q],
    queryFn: ({ signal }) => fetchGlobalSearch(q, signal),
    enabled: q.length > 0,
  });

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nextQ = (new FormData(event.currentTarget).get("q")?.toString() || "").trim();
    if (nextQ) setParams({ q: nextQ });
    else setParams({});
  };

  const data = query.data;
  const totalCount = data
    ? data.tours.length + data.destinations.length + data.guides.length + data.communityPosts.length
    : 0;

  return (
    <main className="content page">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Tìm kiếm toàn hệ thống</p>
          <h1>{q ? `Kết quả cho "${q}"` : "Tìm kiếm hành trình, điểm đến & hướng dẫn viên"}</h1>
        </div>
      </div>

      <form className="search-bar" role="search" onSubmit={handleSubmit}>
        <label htmlFor="global-search-page-input" className="sr-only">
          Từ khóa tìm kiếm
        </label>
        <input
          key={q}
          id="global-search-page-input"
          name="q"
          type="search"
          defaultValue={q}
          maxLength={200}
          placeholder="Nhập tên tour, tỉnh thành, hướng dẫn viên hoặc chủ đề trải nghiệm..."
        />
        <button type="submit" className="primary-button">
          <Search size={16} aria-hidden="true" />
          Tìm kiếm
        </button>
      </form>

      {!q && (
        <>
        <div className="state">
          <strong>Nhập từ khóa để bắt đầu tìm kiếm</strong>
          <p>Bạn có thể tìm theo tour du lịch, điểm đến, hướng dẫn viên hoặc bài viết chia sẻ từ cộng đồng.</p>
        </div>
        <QueryState empty />
        </>
      )}

      {q && query.isLoading && (
        <div className="state" aria-live="polite">
          Đang tìm kiếm trên toàn hệ thống…
        </div>
      )}

      {q && (
        <QueryState
          error={query.error as Error | null}
          empty={!query.isLoading && !query.error && totalCount === 0}
          onRetry={() => void query.refetch()}
          onReset={() => setParams({})}
        />
      )}

      {q && data && totalCount > 0 && (
        <>
          <p role="status" style={{ color: "var(--ht-ink-muted)", marginBottom: "1.5rem" }}>
            Tìm thấy <strong>{totalCount}</strong> kết quả liên quan.
          </p>

          {/* 1. Tour du lịch */}
          <section className="detail-section" aria-label="Tour du lịch">
            <div className="section-heading">
              <h2 style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                <Compass size={20} aria-hidden="true" />
                Tour du lịch ({data.tours.length})
              </h2>
              <Link to={`/tours?q=${encodeURIComponent(q)}`}>Lọc nâng cao tour →</Link>
            </div>
            {data.tours.length === 0 ? (
              <p style={{ color: "var(--ht-ink-muted)" }}>Không có tour nào khớp với từ khóa này.</p>
            ) : (
              <div className="tour-grid">
                {data.tours.map((tour) => (
                  <TourCard key={tour.id} tour={tour} />
                ))}
              </div>
            )}
          </section>

          {/* 2. Điểm đến */}
          <section className="detail-section" aria-label="Điểm đến">
            <div className="section-heading">
              <h2 style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                <MapPin size={20} aria-hidden="true" />
                Điểm đến ({data.destinations.length})
              </h2>
              <Link to="/destinations">Tất cả điểm đến →</Link>
            </div>
            {data.destinations.length === 0 ? (
              <p style={{ color: "var(--ht-ink-muted)" }}>Không có điểm đến nào khớp với từ khóa này.</p>
            ) : (
              <div className="destination-grid">
                {data.destinations.map((dest) => (
                  <Link key={dest.id} to={`/destinations/${dest.slug}`} className="destination-card">
                    <img
                      src={safeImageUrl(dest.heroImageUrl || dest.hero_image_url) || "/assets/hero-bg.jpg"}
                      alt={dest.name}
                      loading="lazy"
                    />
                    <div>
                      <h2>{dest.name}</h2>
                      <p>{dest.province}</p>
                      <span>{dest.summary}</span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </section>

          {/* 3. Hướng dẫn viên */}
          <section className="detail-section" aria-label="Hướng dẫn viên">
            <div className="section-heading">
              <h2 style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                <UserCheck size={20} aria-hidden="true" />
                Hướng dẫn viên ({data.guides.length})
              </h2>
              <Link to={`/guides?q=${encodeURIComponent(q)}`}>Xem đội ngũ hướng dẫn viên →</Link>
            </div>
            {data.guides.length === 0 ? (
              <p style={{ color: "var(--ht-ink-muted)" }}>Không có hướng dẫn viên nào khớp với từ khóa này.</p>
            ) : (
              <div className="detail-meta-grid">
                {data.guides.map((guide) => (
                  <article key={guide.id} className="detail-box">
                    <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.6rem" }}>
                      {safeImageUrl(guide.avatarUrl) ? (
                        <img
                          src={safeImageUrl(guide.avatarUrl)}
                          alt={guide.fullName}
                          width={48}
                          height={48}
                          style={{ width: 48, height: 48, borderRadius: "50%", objectFit: "cover" }}
                          loading="lazy"
                        />
                      ) : (
                        <span className="ht-user-avatar" style={{ width: 48, height: 48 }} aria-hidden="true">
                          {guide.fullName.slice(0, 2).toUpperCase()}
                        </span>
                      )}
                      <div>
                        <h3 style={{ margin: 0 }}>{guide.fullName}</h3>
                        {guide.title && <small style={{ color: "var(--ht-ink-muted)" }}>{guide.title}</small>}
                      </div>
                    </div>
                    {guide.shortBio && <p style={{ color: "var(--ht-ink-body)", margin: "0 0 0.65rem" }}>{guide.shortBio}</p>}
                    <Link to={`/guides/${guide.slug}`} className="secondary-button" style={{ display: "inline-block", textDecoration: "none", padding: "0.45rem 0.9rem" }}>
                      Xem hồ sơ
                    </Link>
                  </article>
                ))}
              </div>
            )}
          </section>

          {/* 4. Bài viết trải nghiệm */}
          <section className="detail-section" aria-label="Bài viết trải nghiệm">
            <div className="section-heading">
              <h2 style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                <MessageSquare size={20} aria-hidden="true" />
                Bài viết trải nghiệm ({data.communityPosts.length})
              </h2>
              <Link to={`/experiences?q=${encodeURIComponent(q)}`}>Xem cộng đồng trải nghiệm →</Link>
            </div>
            {data.communityPosts.length === 0 ? (
              <p style={{ color: "var(--ht-ink-muted)" }}>Không có bài viết trải nghiệm nào khớp với từ khóa này.</p>
            ) : (
              <div className="detail-meta-grid">
                {data.communityPosts.map((post) => (
                  <article key={post.id} className="detail-box">
                    <p className="eyebrow" style={{ margin: "0 0 0.3rem" }}>{post.topic || "Trải nghiệm"}</p>
                    <h3 style={{ margin: "0 0 0.4rem" }}>{post.title}</h3>
                    <p style={{ color: "var(--ht-ink-body)", margin: "0 0 0.65rem" }}>
                      {post.body.length > 160 ? `${post.body.slice(0, 160)}…` : post.body}
                    </p>
                    <small style={{ color: "var(--ht-ink-muted)", display: "block", marginBottom: "0.5rem" }}>
                      Bởi {post.author?.fullName || "Thành viên"} · {post.likesCount} thích · {post.commentsCount} bình luận
                    </small>
                    <Link to={`/experiences?q=${encodeURIComponent(post.title)}`} style={{ color: "var(--ht-botanical)", fontWeight: 700 }}>
                      Đọc trong cộng đồng →
                    </Link>
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}
