import UserAvatar from "../../../components/ui/UserAvatar";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowRight, Camera, PenSquare } from "lucide-react";
import { fetchDestinations } from "../../../services/api/catalogApi";
import { fetchCommunityPosts, type CommunityPost } from "../../../services/api/communityApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import { safeImageUrl } from "../../../utils/safeImageUrl";
import CatalogImage from "../../catalog/components/CatalogImage";
import CommunityPostCard from "../components/CommunityPostCard";
import CreateEditPostModal from "../components/CreateEditPostModal";
import "../../catalog/styles/catalog.css";
import "../community.css";

const TABS = [
  { key: "latest", label: "Mới nhất" },
  { key: "featured", label: "Nổi bật" },
  { key: "following", label: "Đang theo dõi" },
] as const;

const TOPICS = ["", "Tắm rừng", "Thiền & Yoga", "Trekking", "Ẩm thực lành", "Kinh nghiệm du lịch"];

function firstPostImage(post: CommunityPost): string {
  const fromImages = post.images?.map((i) => safeImageUrl(i.url)).find(Boolean);
  if (fromImages) return fromImages;
  const fromUrls = post.imageUrls?.map((u) => safeImageUrl(u)).find(Boolean);
  return fromUrls || "";
}

export default function ExperiencesPage() {
  const [params, setParams] = useSearchParams();
  const auth = useAuthSession();
  const navigate = useNavigate();
  const [modalOpen, setModalOpen] = useState(false);
  const [editingPost, setEditingPost] = useState<CommunityPost | null>(null);

  const tab = (params.get("tab") as "latest" | "featured" | "following") || "latest";
  const topic = params.get("topic") || "";
  const q = params.get("q") || "";
  const postId = params.get("post") || "";
  const page = Math.max(1, Number(params.get("page") || "1") || 1);

  const postsQuery = useQuery({
    queryKey: ["private", auth.data?.id ?? "guest", "community-posts", { tab, topic, q, page, postId }],
    queryFn: ({ signal }) => fetchCommunityPosts({ tab, topic, q, page, postId, pageSize: 10 }, signal),
  });

  const destinationsQuery = useQuery({
    queryKey: ["destinations"],
    queryFn: ({ signal }) => fetchDestinations(signal),
    staleTime: 60_000,
  });

  const updateParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    if (key !== "post") next.delete("post");
    setParams(next);
  };

  const openComposer = () => {
    if (!auth.data) {
      navigate("/login?next=/experiences");
      return;
    }
    setEditingPost(null);
    setModalOpen(true);
  };

  const posts = postsQuery.data?.items ?? [];
  const allDestinations = destinationsQuery.data ?? [];
  const destBySlug = new Map(allDestinations.map((d) => [d.slug, d]));

  // Up to 3 real image-backed posts for the fanned Polaroid stack
  const polaroidPosts = posts
    .map((post) => ({ post, image: firstPostImage(post) }))
    .filter((entry) => Boolean(entry.image))
    .slice(0, 3);

  // Extract real linked destinations from current posts for the sticky aside
  const mentionedSlugs = new Set<string>();
  const asideDestinations: Array<{ slug: string; name: string; province: string; image: string }> = [];
  for (const post of posts) {
    const slug = post.destination?.slug;
    if (!slug || mentionedSlugs.has(slug)) continue;
    mentionedSlugs.add(slug);
    const full = destBySlug.get(slug);
    asideDestinations.push({
      slug,
      name: full?.name || post.destination?.name || slug,
      province: full?.province || "",
      image: full?.heroImageUrl || full?.hero_image_url || firstPostImage(post) || "/assets/tea-hills-bg.jpg",
    });
  }

  const showingFallbackDestinations = asideDestinations.length === 0 && allDestinations.length > 0;
  const sidebarItems = showingFallbackDestinations
    ? allDestinations.slice(0, 3).map((d) => ({
        slug: d.slug,
        name: d.name,
        province: d.province,
        image: d.heroImageUrl || d.hero_image_url || "/assets/tea-hills-bg.jpg",
      }))
    : asideDestinations;

  const scrollToPost = (targetId: string) => {
    document.getElementById(`post-${targetId}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="exp-page-shell experiences-page">
      {/* EDITORIAL POLAROID HERO (mode2) */}
      <section className="exp-hero-band" aria-label="Cộng đồng trải nghiệm Healing Tourism">
        <div className="exp-hero">
          <div className="exp-hero-words">
            <h1>
              Chuyện{" "}
              <svg className="exp-flight" viewBox="0 0 158 78" aria-hidden="true" fill="none">
                <path d="M3 58C45 82 87 25 56 28C26 31 67 93 121 29" stroke="currentColor" strokeWidth="2.2" strokeDasharray="5 6" strokeLinecap="round" />
                <path d="M105 17L153 4L134 49L125 28L105 17Z" fill="#dcfc57" stroke="currentColor" strokeWidth="2.6" strokeLinejoin="round" />
                <path d="M125 28L153 4" stroke="currentColor" strokeWidth="2.6" />
              </svg>
              <em>đường đi.
                <svg viewBox="0 0 340 20" preserveAspectRatio="none" aria-hidden="true">
                  <path d="M1 17 Q137 -9 338 9 Q284 9 323 15 Q137 5 1 19Z" fill="#c8ec70" />
                </svg>
              </em>
            </h1>
            <p className="exp-invite">Có khoảnh khắc nào trong chuyến đi mà bạn vẫn nhớ mãi?</p>
            <div className="exp-hero-actions">
              <button type="button" className="exp-btn-dark" onClick={openComposer}>
                <PenSquare size={17} aria-hidden="true" />
                <span>Thêm bài viết</span>
              </button>
              {postsQuery.data && posts.length > 0 && (
                <button type="button" className="exp-read" onClick={() => document.getElementById("journal-feed")?.scrollIntoView()}>
                  Đọc {postsQuery.data.meta.totalItems} bài viết <ArrowDown size={16} aria-hidden="true" />
                </button>
              )}
            </div>
          </div>

          {polaroidPosts.length > 0 && (
            <div className="exp-hero-prints" aria-label="Khoảnh khắc nổi bật từ cộng đồng">
              {polaroidPosts.map(({ post, image }, idx) => {
                const label = post.destination?.name || post.topic || post.title || "Trải nghiệm";
                return (
                  <button
                    key={post.id}
                    type="button"
                    className={`exp-print exp-print-${idx}`}
                    aria-label={`Đọc ${post.title || label}`}
                    onClick={() => scrollToPost(post.id)}
                  >
                    <CatalogImage src={image} alt="" eager sizes="(max-width: 960px) 46vw, 22vw" />
                    <b>{label}</b>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* EDITORIAL TITLEBAR & 2-COLUMN FEED */}
      <main id="journal-feed" className="exp-body page">
        <div className="exp-titlebar">
          <h2>Nhật ký cộng đồng</h2>

          <div className="community-tabs" role="tablist" aria-label="Phân loại bài viết">
            {TABS.map((item) => (
              <button
                key={item.key}
                type="button"
                role="tab"
                aria-selected={tab === item.key}
                className={`community-tab-btn ${tab === item.key ? "is-active" : ""}`}
                onClick={() => updateParam("tab", item.key)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <div className="community-topics" aria-label="Lọc theo chủ đề">
          {TOPICS.map((t) => {
            const active = topic === t;
            return (
              <button
                key={t || "all"}
                type="button"
                className={`filter-pill-btn ${active ? "is-active" : ""}`}
                aria-pressed={active}
                onClick={() => updateParam("topic", t)}
              >
                {t || "Tất cả chủ đề"}
              </button>
            );
          })}
        </div>

        <div className="exp-feed-layout">
          <div className="community-wrap">
            <div className="community-composer-prompt">
              <UserAvatar person={auth.data} viewer={auth.data} size={36} />
              <button type="button" className="community-prompt-btn" onClick={openComposer}>
                Chia sẻ chuyến đi của bạn...
              </button>
              <button type="button" className="community-photo-cta" onClick={openComposer}>
                <Camera size={16} aria-hidden="true" />
                <span>Đăng ảnh</span>
              </button>
            </div>

            {postId && (
              <button type="button" className="secondary-button community-back-feed" onClick={() => setParams({})}>
                ← Xem tất cả bài viết
              </button>
            )}

            {postsQuery.isLoading && (
              <div aria-busy="true" aria-label="Đang tải bài viết cộng đồng" className="community-feed">
                {[1, 2].map((i) => (
                  <div key={i} className="catalog-skeleton community-post-skeleton" />
                ))}
              </div>
            )}

            <QueryState
              error={postsQuery.error as Error | null}
              empty={!postsQuery.isLoading && !postsQuery.error && posts.length === 0}
              onRetry={() => void postsQuery.refetch()}
              onReset={topic || q || postId ? () => setParams({}) : undefined}
            />

            {posts.length > 0 && (
              <>
                <div className="community-feed">
                  {posts.map((post) => (
                    <div key={`${auth.data?.id ?? "guest"}-${post.id}`} id={`post-${post.id}`}>
                      <CommunityPostCard
                        post={post}
                        onEdit={(p) => {
                          setEditingPost(p);
                          setModalOpen(true);
                        }}
                      />
                    </div>
                  ))}
                </div>

                {postsQuery.data && postsQuery.data.meta.totalPages > 1 && (
                  <nav className="pagination" aria-label="Phân trang bài viết">
                    <button
                      type="button"
                      disabled={page <= 1}
                      onClick={() => updateParam("page", String(page - 1))}
                    >
                      ← Trang trước
                    </button>
                    <span>
                      Trang {postsQuery.data.meta.page} / {postsQuery.data.meta.totalPages}
                    </span>
                    <button
                      type="button"
                      disabled={page >= postsQuery.data.meta.totalPages}
                      onClick={() => updateParam("page", String(page + 1))}
                    >
                      Trang sau →
                    </button>
                  </nav>
                )}
              </>
            )}
          </div>

          {/* STICKY RIGHT ASIDE */}
          <aside className="exp-aside" aria-label="Điểm đến liên quan và lối tắt">
            {sidebarItems.length > 0 && (
              <div className="exp-aside-block">
                <h3>{showingFallbackDestinations ? "Điểm đến gợi ý" : "Điểm đến trong bài"}</h3>
                {sidebarItems.map((dest) => (
                  <Link key={dest.slug} to={`/destinations/${dest.slug}`} className="exp-aside-row">
                    <CatalogImage src={dest.image} alt={dest.name} sizes="110px" />
                    <span>
                      <strong>{dest.name}</strong>
                      {dest.province && <small>{dest.province}</small>}
                    </span>
                  </Link>
                ))}
              </div>
            )}

            <div className="exp-aside-block">
              <h3>Góc cá nhân</h3>
              {postsQuery.data && (
                <p className="exp-aside-stat">
                  Đang hiển thị <strong>{posts.length}</strong> /{" "}
                  <strong>{postsQuery.data.meta.totalItems}</strong> bài chia sẻ đã xuất bản.
                </p>
              )}
              <div className="exp-aside-links">
                <Link to={auth.data ? "/my-posts" : "/login?next=/my-posts"}>
                  <span>Bài viết của tôi</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
                <Link to={auth.data ? "/saved-posts" : "/login?next=/saved-posts"}>
                  <span>Bài viết đã lưu</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
                <Link to="/destinations">
                  <span>Tất cả điểm đến</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </div>
          </aside>
        </div>
      </main>

      <CreateEditPostModal
        key={auth.data?.id ?? "guest"}
        open={modalOpen}
        editingPost={editingPost}
        onClose={() => setModalOpen(false)}
      />
    </div>
  );
}
