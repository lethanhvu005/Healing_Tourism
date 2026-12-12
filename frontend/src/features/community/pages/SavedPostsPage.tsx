import { Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchCommunityPosts } from "../../../services/api/communityApi";
import { useAuthSession } from "../../../services/api/queryKeys";
import QueryState from "../../../components/ui/QueryState";
import CommunityPostCard from "../components/CommunityPostCard";
import "../community.css";

export default function SavedPostsPage() {
  const auth = useAuthSession();

  const query = useQuery({
    queryKey: ["private", auth.data?.id, "community-posts", "bookmarked"],
    queryFn: ({ signal }) => fetchCommunityPosts({ bookmarked: true, pageSize: 20 }, signal),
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
    return <Navigate to="/login?next=/saved-posts" replace />;
  }

  return (
    <main className="content page">
      <div className="community-wrap">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Tài khoản của tôi</p>
            <h1>Bài viết đã lưu</h1>
          </div>
        </div>

        {query.isLoading && (
          <div className="state" aria-live="polite">
            Đang tải bài viết đã lưu…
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
              <CommunityPostCard key={post.id} post={post} />
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
