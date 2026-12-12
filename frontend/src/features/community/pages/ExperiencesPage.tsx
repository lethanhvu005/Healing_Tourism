import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Camera, PenSquare } from "lucide-react";
import { fetchCommunityPosts, type CommunityPost } from "../../../services/api/communityApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import CommunityPostCard from "../components/CommunityPostCard";
import CreateEditPostModal from "../components/CreateEditPostModal";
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
  const page = Math.max(1, Number(params.get("page") || "1") || 1);

  const postsQuery = useQuery({
    queryKey: ["private", auth.data?.id ?? "guest", "community-posts", { tab, topic, q, page }],
    queryFn: ({ signal }) => fetchCommunityPosts({ tab, topic, q, page, pageSize: 10 }, signal),
  });

  const updateParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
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
    <main className="content page">
      <div className="community-wrap">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Cộng đồng Healing Tourism</p>
            <h1>Trải nghiệm &amp; Chia sẻ hành trình</h1>
          </div>
          <button type="button" className="primary-button" style={{ marginTop: 0 }} onClick={openComposer}>
            <PenSquare size={16} aria-hidden="true" />
            Đăng bài
          </button>
        </div>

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
          <div className="state" aria-live="polite">
            Đang tải bài viết cộng đồng…
          </div>
        )}

        <QueryState
          error={postsQuery.error as Error | null}
          empty={!postsQuery.isLoading && !postsQuery.error && postsQuery.data?.items.length === 0}
          onRetry={() => void postsQuery.refetch()}
          onReset={topic || q ? () => setParams({}) : undefined}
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

      <CreateEditPostModal key={auth.data?.id ?? "guest"} open={modalOpen} editingPost={editingPost} onClose={() => setModalOpen(false)} />
    </main>
  );
}
