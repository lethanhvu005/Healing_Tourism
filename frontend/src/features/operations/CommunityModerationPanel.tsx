import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  fetchModerationPosts,
  fetchModerationReports,
  moderateCommunityPost,
  resolveCommunityReport,
} from "../../services/api/communityApi";
import QueryState from "../../components/ui/QueryState";

export default function CommunityModerationPanel() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("PENDING");
  const [reasonMap, setReasonMap] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState("");

  const postsQuery = useQuery({
    queryKey: ["private", "moderation-posts", statusFilter],
    queryFn: ({ signal }) => fetchModerationPosts(statusFilter, signal),
    retry: false,
  });

  const reportsQuery = useQuery({
    queryKey: ["private", "moderation-reports"],
    queryFn: ({ signal }) => fetchModerationReports(signal),
    retry: false,
  });

  const actionMut = useMutation({
    mutationFn: ({
      postId,
      action,
      reason,
    }: {
      postId: string;
      action: "APPROVE" | "REJECT" | "HIDE" | "RESTORE";
      reason: string;
    }) => moderateCommunityPost(postId, action, reason),
    onSuccess: () => {
      setFeedback("Đã cập nhật trạng thái kiểm duyệt bài viết.");
      void qc.invalidateQueries({ queryKey: ["private", "moderation-posts"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const resolveMut = useMutation({
    mutationFn: ({ reportId, resolution }: { reportId: string; resolution: string }) =>
      resolveCommunityReport(reportId, resolution),
    onSuccess: () => {
      setFeedback("Đã xử lý báo cáo vi phạm.");
      void qc.invalidateQueries({ queryKey: ["private", "moderation-reports"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  return (
    <section aria-label="Kiểm duyệt cộng đồng">
      {feedback && (
        <p role="status" className="availability" style={{ marginBottom: "1rem" }}>
          {feedback}
        </p>
      )}

      <div className="detail-box" style={{ marginBottom: "1.25rem" }}>
        <div className="section-heading" style={{ marginBottom: "1rem" }}>
          <h2>Bài viết cộng đồng</h2>
          <div className="filter-field" style={{ minWidth: 180 }}>
            <label htmlFor="mod-post-status">Lọc trạng thái</label>
            <select
              id="mod-post-status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="PENDING">Chờ duyệt (PENDING)</option>
              <option value="PUBLISHED">Đã xuất bản (PUBLISHED)</option>
              <option value="REJECTED">Đã từ chối (REJECTED)</option>
              <option value="HIDDEN">Đã ẩn (HIDDEN)</option>
              <option value="">Tất cả</option>
            </select>
          </div>
        </div>

        {postsQuery.isLoading && <p role="status">Đang tải bài viết chờ duyệt…</p>}
        <QueryState
          error={postsQuery.error as Error | null}
          empty={!postsQuery.isLoading && !postsQuery.error && postsQuery.data?.length === 0}
          onRetry={() => void postsQuery.refetch()}
        />

        {postsQuery.data && postsQuery.data.length > 0 && (
          <div className="itinerary-list">
            {postsQuery.data.map((post) => {
              const reason = reasonMap[post.id] || "";
              return (
                <article key={post.id} className="detail-box" style={{ background: "var(--ht-canvas-alabaster)" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", flexWrap: "wrap" }}>
                    <strong>{post.title}</strong>
                    <span>{post.status}</span>
                  </div>
                  <small style={{ color: "var(--ht-ink-muted)" }}>
                    Tác giả: {post.author?.fullName || "Thành viên"} · {new Date(post.createdAt).toLocaleString("vi-VN")}
                  </small>
                  <p style={{ margin: "0.5rem 0", whiteSpace: "pre-wrap" }}>{post.body}</p>
                  <div className="filter-field" style={{ marginBottom: "0.6rem" }}>
                    <label htmlFor={`mod-reason-${post.id}`}>Lý do kiểm duyệt</label>
                    <input
                      id={`mod-reason-${post.id}`}
                      value={reason}
                      onChange={(e) => setReasonMap((prev) => ({ ...prev, [post.id]: e.target.value }))}
                      placeholder="Nhập ghi chú/lý do kiểm duyệt..."
                    />
                  </div>
                  <div className="detail-actions" style={{ margin: 0 }}>
                    <button
                      type="button"
                      className="primary-button"
                      style={{ marginTop: 0, padding: "0.5rem 0.9rem" }}
                      disabled={actionMut.isPending}
                      onClick={() => actionMut.mutate({ postId: post.id, action: "APPROVE", reason: reason || "Đạt tiêu chuẩn cộng đồng" })}
                    >
                      Duyệt (APPROVE)
                    </button>
                    <button
                      type="button"
                      className="secondary-button"
                      disabled={actionMut.isPending}
                      onClick={() => actionMut.mutate({ postId: post.id, action: "REJECT", reason: reason || "Nội dung chưa phù hợp" })}
                    >
                      Từ chối (REJECT)
                    </button>
                    <button
                      type="button"
                      className="secondary-button"
                      disabled={actionMut.isPending}
                      onClick={() => actionMut.mutate({ postId: post.id, action: "HIDE", reason: reason || "Tạm ẩn để rà soát" })}
                    >
                      Ẩn (HIDE)
                    </button>
                    <button
                      type="button"
                      className="secondary-button"
                      disabled={actionMut.isPending}
                      onClick={() => actionMut.mutate({ postId: post.id, action: "RESTORE", reason: reason || "Khôi phục bài viết" })}
                    >
                      Khôi phục (RESTORE)
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>

      <div className="detail-box">
        <h2>Báo cáo vi phạm từ người dùng</h2>
        {reportsQuery.isLoading && <p role="status">Đang tải danh sách báo cáo…</p>}
        <QueryState
          error={reportsQuery.error as Error | null}
          empty={!reportsQuery.isLoading && !reportsQuery.error && reportsQuery.data?.length === 0}
          onRetry={() => void reportsQuery.refetch()}
        />
        {reportsQuery.data && reportsQuery.data.length > 0 && (
          <div className="operations-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Bài viết</th>
                  <th>Lý do báo cáo</th>
                  <th>Trạng thái</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {reportsQuery.data.map((rep) => (
                  <tr key={rep.id}>
                    <td>{rep.postTitle || rep.postId}</td>
                    <td>{rep.reason}</td>
                    <td>{rep.status}</td>
                    <td>
                      <button
                        type="button"
                        className="secondary-button"
                        style={{ padding: "0.35rem 0.75rem" }}
                        disabled={resolveMut.isPending}
                        onClick={() => resolveMut.mutate({ reportId: rep.id, resolution: "RESOLVED" })}
                      >
                        Đánh dấu đã xử lý
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
