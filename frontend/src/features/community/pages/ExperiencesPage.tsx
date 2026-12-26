import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Camera, Leaf, PenSquare } from "lucide-react";
import { fetchCommunityPosts, type CommunityPost } from "../../../services/api/communityApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import CommunityPostCard from "../components/CommunityPostCard";
import CreateEditPostModal from "../components/CreateEditPostModal";
import CatalogImage from "../../catalog/components/CatalogImage";
import "../../catalog/styles/catalog.css";
import "../community.css";

const TABS = [
  { key: "latest", label: "Mới nhất" },
  { key: "featured", label: "Nổi bật" },
  { key: "following", label: "Đang theo dõi" },
] as const;

const TOPICS = ["", "Tắm rừng", "Thiền & Yoga", "Trekking", "Ẩm thực lành", "Kinh nghiệm du lịch"];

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

  return (
    <main className="content page catalog-page experiences-page">
      <header className="catalog-banner journey-banner community-banner">
        <CatalogImage src="/assets/hero-bg.jpg" panorama alt="" sizes="(min-width: 1560px) 1440px, 94vw" />
        <div>
          <p><Leaf size={17} aria-hidden="true" /> Cộng đồng Healing Tourism</p>
          <h1>Trải nghiệm &amp; Chia sẻ hành trình</h1>
          <span>Lưu lại những khoảnh khắc đáng nhớ và tìm cảm hứng cho chuyến đi tiếp theo.</span>
          <button type="button" className="journey-cta" onClick={openComposer}>
            <PenSquare size={17} aria-hidden="true" /> {auth.data ? "Thêm bài viết" : "Đăng bài"}
          </button>
        </div>
      </header>
      <div className="community-layout">
      <div className="community-wrap">
        <div className="community-composer-prompt">
          <span className="ht-user-avatar" aria-hidden="true">
            {(auth.data?.fullName || "HT").slice(0, 2).toUpperCase()}
          </span>
          <button type="button" className="community-prompt-btn" onClick={openComposer}>
            Chia sẻ chuyến đi của bạn...
          </button>
          <button type="button" className="community-photo-cta" onClick={openComposer}>
            <Camera size={16} aria-hidden="true" />
            <span>Thêm ảnh</span>
          </button>
        </div>

        {postId && <button type="button" className="secondary-button community-back-feed" onClick={() => setParams({})}>← Xem tất cả bài viết</button>}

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

        {postsQuery.isLoading && (
          <div aria-busy="true" aria-label="Đang tải bài viết cộng đồng" className="community-feed">
            {[1, 2].map(i => <div key={i} className="catalog-skeleton community-post-skeleton" />)}
          </div>
        )}

        <QueryState
          error={postsQuery.error as Error | null}
          empty={!postsQuery.isLoading && !postsQuery.error && postsQuery.data?.items.length === 0}
          onRetry={() => void postsQuery.refetch()}
          onReset={topic || q || postId ? () => setParams({}) : undefined}
        />

        {postsQuery.data && postsQuery.data.items.length > 0 && (
          <>
            <div className="community-feed">
              {postsQuery.data.items.map((post) => (
                <CommunityPostCard
                  key={`${auth.data?.id ?? "guest"}-${post.id}`}
                  post={post}
                  onEdit={(p) => {
                    setEditingPost(p);
                    setModalOpen(true);
                  }}
                />
              ))}
            </div>

            {postsQuery.data.meta.totalPages > 1 && (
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
      <aside className="community-discover">
        <CatalogImage src="/assets/dest-sontra-peninsula.jpg" alt="Bán đảo Sơn Trà" sizes="(min-width: 1024px) 320px, 90vw" />
        <div>
          <h2>Chọn điểm đến tiếp theo</h2>
          <p>Khám phá không gian thiên nhiên và những chuyến đi phù hợp với bạn.</p>
          <Link to="/destinations">Tìm điểm đến <ArrowUpRight size={17} aria-hidden="true" /></Link>
        </div>
      </aside>
      </div>

      <CreateEditPostModal key={auth.data?.id ?? "guest"} open={modalOpen} editingPost={editingPost} onClose={() => setModalOpen(false)} />
    </main>
  );
}


