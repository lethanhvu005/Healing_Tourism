import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PenSquare } from "lucide-react";
import { fetchCommunityPosts, type CommunityPost } from "../../../services/api/communityApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import CommunityPostCard from "../components/CommunityPostCard";
import CreateEditPostModal from "../components/CreateEditPostModal";
import "../community.css";

export default function MyPostsPage() {
  const auth = useAuthSession();
  const [modalOpen, setModalOpen] = useState(false);
  const [editingPost, setEditingPost] = useState<CommunityPost | null>(null);

  const query = useQuery({
    queryKey: ["private", auth.data?.id, "community-posts", "mine"],
    queryFn: ({ signal }) => fetchCommunityPosts({ mine: true, pageSize: 20 }, signal),
    enabled: Boolean(auth.data),
  });

  if (auth.isLoading) {
    return (
      <main className="content page">
        <p role="status">Đang kiểm tra phiên đăng nhập…</p>
      </main>
    );
  }
  if (!auth.data) {
    return <Navigate to="/login?next=/my-posts" replace />;
  }

  return (
    <main className="content page">
      <div className="community-wrap">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Tài khoản của tôi</p>
            <h1>Bài viết của tôi</h1>
          </div>
          <button
            type="button"
            className="primary-button"
            style={{ marginTop: 0 }}
            onClick={() => {
              setEditingPost(null);
              setModalOpen(true);
            }}
          >
            <PenSquare size={16} aria-hidden="true" />
            Viết bài mới
          </button>
        </div>

        {query.isLoading && (
          <div className="state" aria-live="polite">
            Đang tải bài viết của bạn…
          </div>
        )}

        <QueryState
          error={query.error as Error | null}
          empty={!query.isLoading && !query.error && query.data?.items.length === 0}
          onRetry={() => void query.refetch()}
        />

        {query.data && query.data.items.length > 0 && (
          <div className="community-feed">
            {query.data.items.map((post) => (
              <CommunityPostCard
                key={post.id}
                post={post}
                onEdit={(p) => {
                  setEditingPost(p);
                  setModalOpen(true);
                }}
              />
            ))}
          </div>
        )}
      </div>

      <CreateEditPostModal open={modalOpen} editingPost={editingPost} onClose={() => setModalOpen(false)} />
    </main>
  );
}
