import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bookmark,
  Camera,
  ChevronDown,
  Compass,
  Edit3,
  Flag,
  Heart,
  MapPin,
  MessageCircle,
  Share2,
  Trash2,
  UserPlus,
} from "lucide-react";
import {
  createPostComment,
  deleteCommunityPost,
  deletePostComment,
  fetchPostComments,
  reportCommunityContent,
  toggleFollowUser,
  togglePostBookmark,
  togglePostReaction,
  type CommunityPost,
  type ReactionKind,
} from "../../../services/api/communityApi";
import Dialog from "../../../components/ui/Dialog";
import { useAuthSession } from "../../../services/api/queryKeys";
import { safeImageUrl } from "../../../utils/safeImageUrl";

interface CommunityPostCardProps {
  post: CommunityPost;
  onEdit?: (post: CommunityPost) => void;
}

const STATUS_LABELS: Record<string, string> = {
  DRAFT: "Bản nháp",
  PENDING: "Chờ duyệt",
  PUBLISHED: "Đã xuất bản",
  REJECTED: "Từ chối",
  HIDDEN: "Đã ẩn",
};

const REACTIONS: { kind: ReactionKind; emoji: string; label: string }[] = [
  { kind: "LIKE", emoji: "👍", label: "Thích" },
  { kind: "LOVE", emoji: "❤️", label: "Yêu thích" },
  { kind: "CARE", emoji: "🤗", label: "Thương thương" },
  { kind: "HAHA", emoji: "😆", label: "Haha" },
  { kind: "WOW", emoji: "😮", label: "Wow" },
  { kind: "SAD", emoji: "😢", label: "Buồn" },
  { kind: "ANGRY", emoji: "😠", label: "Tức giận" },
];

export default function CommunityPostCard({ post, onEdit }: CommunityPostCardProps) {
  const auth = useAuthSession();
  const user = auth.data;
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [showComments, setShowComments] = useState(false);
  const [showReactions, setShowReactions] = useState(false);
  const [commentText, setCommentText] = useState("");
  const [commentFiles, setCommentFiles] = useState<File[]>([]);
  const [commentPreviews, setCommentPreviews] = useState<string[]>([]);
  const [commentError, setCommentError] = useState("");
  const [replyToId, setReplyToId] = useState<string | null>(null);
  const [showReport, setShowReport] = useState(false);
  const [reportReason, setReportReason] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [feedback, setFeedback] = useState("");

  useEffect(() => {
    const urls = commentFiles.map(file => URL.createObjectURL(file));
    setCommentPreviews(urls);
    return () => urls.forEach(url => URL.revokeObjectURL(url));
  }, [commentFiles]);

  const commentsQuery = useQuery({
    queryKey: ["private", user?.id ?? "guest", "community-comments", post.id],
    queryFn: ({ signal }) => fetchPostComments(post.id, signal),
    enabled: showComments,
  });

  const requireLogin = () => {
    if (!user) {
      navigate("/login?next=/experiences");
      return false;
    }
    return true;
  };

  const selectedReaction = post.isLiked ? (post.reactionKind || "LIKE") : null;
  const activeReaction = REACTIONS.find(reaction => reaction.kind === selectedReaction);
  const likeMut = useMutation({
    mutationFn: (kind: ReactionKind | null) => togglePostReaction(post.id, kind === null, kind ?? "LIKE"),
    onSuccess: () => void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") }),
  });

  const bookmarkMut = useMutation({
    mutationFn: () => togglePostBookmark(post.id, Boolean(post.isBookmarked)),
    onSuccess: () => {
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") });
      void qc.invalidateQueries({ queryKey: ["private"] });
    },
  });

  const followMut = useMutation({
    mutationFn: () => toggleFollowUser(post.author.id, Boolean(post.author.isFollowing)),
    onSuccess: () => void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") }),
  });

  const commentMut = useMutation({
    mutationFn: () => createPostComment(post.id, commentText.trim(), replyToId, commentFiles),
    onSuccess: () => {
      setCommentText("");

      setCommentFiles([]);

      setCommentError("");
      setReplyToId(null);
      void qc.invalidateQueries({ queryKey: ["private", user?.id ?? "guest", "community-comments", post.id] });
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") });
      void qc.invalidateQueries({ queryKey: ["private"] });
    },
    onError: (err: Error) => setCommentError(err.message),
  });

  const deleteCommentMut = useMutation({
    mutationFn: (commentId: string) => deletePostComment(commentId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["private", user?.id ?? "guest", "community-comments", post.id] });
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") });
    },
  });

  const deletePostMut = useMutation({
    mutationFn: () => deleteCommunityPost(post.id),
    onSuccess: () => {
      setConfirmDelete(false);
      void qc.invalidateQueries({ predicate: query => query.queryKey.includes("community-posts") });
      void qc.invalidateQueries({ queryKey: ["private"] });
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const reportMut = useMutation({
    mutationFn: () => reportCommunityContent(post.id, reportReason.trim()),
    onSuccess: () => {
      setShowReport(false);
      setReportReason("");
      setFeedback("Đã gửi báo cáo tới quản trị viên.");
    },
    onError: (err: Error) => setFeedback(err.message),
  });

  const isOwner = Boolean(post.isOwner || (user && user.id === post.author?.id));
  const gallery = [
    ...(post.images?.map((img) => ({ url: safeImageUrl(img.url), alt: img.altText || post.title })) || []),
    ...(post.imageUrls?.map((url) => ({ url: safeImageUrl(url), alt: post.title })) || []),
  ].filter((img) => Boolean(img.url));

  const handleCommentFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    if (!requireLogin()) { event.target.value = ""; return; }
    const selected = Array.from(event.target.files || []);
    setCommentError("");
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    const valid: File[] = [];
    for (const file of selected) {
      if (!allowed.includes(file.type)) {
        setCommentError(`Định dạng ảnh không hỗ trợ: ${file.name} (chỉ JPEG, PNG, WebP).`);
        continue;
      }
      if (file.size > 5 * 1024 * 1024) {
        setCommentError(`Ảnh ${file.name} vượt quá 5MB.`);
        continue;
      }
      valid.push(file);
    }
    if (commentFiles.length + valid.length > 4) { setCommentError("Mỗi bình luận được đính kèm tối đa 4 ảnh."); event.target.value = ""; return; }
    const combined = [...commentFiles, ...valid];

    setCommentFiles(combined);

    event.target.value = "";
  };

  const removeCommentFile = (index: number) => {

    setCommentFiles((prev) => prev.filter((_, i) => i !== index));

  };

  const handleCommentSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!requireLogin()) return;
    if (!commentText.trim() && commentFiles.length === 0) {
      setCommentError("Vui lòng nhập nội dung hoặc đính kèm ít nhất 1 hình ảnh.");
      return;
    }
    setCommentError("");
    commentMut.mutate();
  };

  const handleShare = async () => {
    const shareUrl = `${window.location.origin}/experiences?post=${encodeURIComponent(post.id)}`;
    if (navigator.share) {
      try { await navigator.share({ title: post.title, url: shareUrl }); return; }
      catch (error) { if (error instanceof DOMException && error.name === "AbortError") return; }
    }
    try {
      await navigator.clipboard.writeText(shareUrl);
      setFeedback("Đã sao chép liên kết bài viết.");
    } catch {
      setFeedback(`Liên kết bài viết: ${shareUrl}`);
    }
  };

  const avatarSrc = safeImageUrl(post.author?.avatarUrl);

  return (
    <article className="post-card">
      <header className="post-header">
        <div className="post-author">
          {avatarSrc ? (
            <img src={avatarSrc} alt="" width={40} height={40} className="ht-user-avatar" style={{ width: 40, height: 40 }} />
          ) : (
            <span className="ht-user-avatar" style={{ width: 40, height: 40 }} aria-hidden="true">
              {(post.author?.fullName || "HT").slice(0, 2).toUpperCase()}
            </span>
          )}
          <div className="post-author-meta">
            <strong>{post.author?.fullName || "Thành viên Healing Tourism"}</strong>
            <small>
              {new Date(post.createdAt).toLocaleDateString("vi-VN", {
                day: "2-digit",
                month: "2-digit",
                year: "numeric",
              })}
              {post.topic ? ` · ${post.topic}` : ""}
            </small>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
          {post.status && post.status !== "PUBLISHED" && (
            <span
              className={`post-status-badge ${
                post.status === "REJECTED" || post.status === "HIDDEN" ? "is-rejected" : ""
              }`}
            >
              {STATUS_LABELS[post.status] || post.status}
            </span>
          )}
          {user && !isOwner && post.author?.id && (
            <button
              type="button"
              className={`post-action-btn ${post.author.isFollowing ? "is-active" : ""}`}
              disabled={followMut.isPending}
              onClick={() => followMut.mutate()}
            >
              <UserPlus size={14} aria-hidden="true" />
              <span>{post.author.isFollowing ? "Đang theo dõi" : "Theo dõi"}</span>
            </button>
          )}
        </div>
      </header>

      <h3 className="post-title">{post.title}</h3>
      <p className="post-body">{post.body}</p>

      {post.moderationReason && (
        <p role="note" style={{ fontSize: "0.85rem", color: "var(--ht-status-danger-text)", margin: "0 0 0.75rem" }}>
          Ghi chú kiểm duyệt: {post.moderationReason}
        </p>
      )}

      {gallery.length > 0 && (
        <div className={`post-gallery ${gallery.length === 1 ? "post-gallery-single" : ""}`}>
          {gallery.map((img, i) => (
            <a className="post-gallery-image" key={`${img.url}-${i}`} href={img.url} target="_blank" rel="noreferrer"><img src={img.url} alt={img.alt} decoding="async" loading="lazy" /></a>
          ))}
        </div>
      )}

      {(post.destination || post.tour || (post.hashtags && post.hashtags.length > 0)) && (
        <div className="post-tags">
          {post.destination && (
            <Link to={`/destinations/${post.destination.slug}`} className="post-link-pill">
              <MapPin size={13} aria-hidden="true" />
              <span>{post.destination.name}</span>
            </Link>
          )}
          {post.tour && (
            <Link to={`/tours/${post.tour.slug}`} className="post-link-pill">
              <Compass size={13} aria-hidden="true" />
              <span>{post.tour.title}</span>
            </Link>
          )}
          {post.hashtags?.map((tag) => (
            <span key={tag} className="post-hashtag">
              #{tag.replace(/^#/, "")}
            </span>
          ))}
        </div>
      )}

      <div className="post-actions">
        <div className="post-reaction-control">
          <button
            type="button"
            className={`post-action-btn ${post.isLiked ? "is-active" : ""}`}
            aria-pressed={Boolean(post.isLiked)}
            disabled={likeMut.isPending}
            onClick={() => { if (requireLogin()) likeMut.mutate(post.isLiked ? null : "LIKE"); }}
          >
            {activeReaction ? <span aria-hidden="true">{activeReaction.emoji}</span> : <Heart size={16} aria-hidden="true" />}
            <span>{post.likesCount} {activeReaction?.label.toLowerCase() || "thích"}</span>
          </button>
          <button type="button" className="post-reaction-picker" aria-label="Chọn cảm xúc"
            aria-expanded={showReactions} disabled={likeMut.isPending}
            onClick={() => { if (requireLogin()) setShowReactions(open => !open); }}>
            <ChevronDown size={15} aria-hidden="true" />
          </button>
          {showReactions && (
            <div className="post-reaction-menu" aria-label="Các cảm xúc">
              {REACTIONS.map(reaction => (
                <button type="button" key={reaction.kind} title={reaction.label} aria-label={reaction.label}
                  aria-pressed={selectedReaction === reaction.kind}
                  onClick={() => { setShowReactions(false); likeMut.mutate(selectedReaction === reaction.kind ? null : reaction.kind); }}>
                  <span aria-hidden="true">{reaction.emoji}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <button
          type="button"
          className={`post-action-btn ${showComments ? "is-active" : ""}`}
          aria-expanded={showComments}
          onClick={() => setShowComments((prev) => !prev)}
        >
          <MessageCircle size={15} aria-hidden="true" />
          <span>{post.commentsCount} bình luận</span>
        </button>

        <button
          type="button"
          className={`post-action-btn ${post.isBookmarked ? "is-active" : ""}`}
          aria-pressed={Boolean(post.isBookmarked)}
          disabled={bookmarkMut.isPending}
          onClick={() => {
            if (requireLogin()) bookmarkMut.mutate();
          }}
        >
          <Bookmark size={15} fill={post.isBookmarked ? "currentColor" : "none"} aria-hidden="true" />
          <span>{post.isBookmarked ? "Đã lưu" : "Lưu bài"}</span>
        </button>

        <button type="button" className="post-action-btn" onClick={() => void handleShare()}>
          <Share2 size={15} aria-hidden="true" />
          <span>Chia sẻ</span>
        </button>

        {!isOwner && (
          <button
            type="button"
            className="post-action-btn"
            onClick={() => {
              if (requireLogin()) setShowReport((prev) => !prev);
            }}
          >
            <Flag size={14} aria-hidden="true" />
            <span>Báo cáo</span>
          </button>
        )}

        {isOwner && onEdit && (
          <button type="button" className="post-action-btn" onClick={() => onEdit(post)}>
            <Edit3 size={14} aria-hidden="true" />
            <span>Sửa</span>
          </button>
        )}

        {isOwner && (
          <button type="button" className="post-action-btn is-danger" onClick={() => setConfirmDelete(true)}>
            <Trash2 size={14} aria-hidden="true" />
            <span>Xóa</span>
          </button>
        )}
      </div>

      {[likeMut.error, bookmarkMut.error, followMut.error, deleteCommentMut.error, commentsQuery.error].filter(Boolean).map((error, index) => <p key={index} role="alert">{(error as Error).message}</p>)}
      {feedback && (
        <p role="status" style={{ margin: "0.6rem 0 0", fontSize: "0.84rem", color: "var(--ht-botanical-ink)" }}>
          {feedback}
        </p>
      )}

      {showReport && (
        <form
          style={{ marginTop: "0.85rem", display: "flex", gap: "0.5rem", flexWrap: "wrap" }}
          onSubmit={(e) => {
            e.preventDefault();
            if (reportReason.trim()) reportMut.mutate();
          }}
        >
          <label htmlFor={`report-${post.id}`} className="sr-only">
            Lý do báo cáo
          </label>
          <input
            id={`report-${post.id}`}
            required
            minLength={5}
            maxLength={300}
            value={reportReason}
            onChange={(e) => setReportReason(e.target.value)}
            placeholder="Nhập lý do báo cáo nội dung này..."
            style={{ flex: 1, minWidth: 200, padding: "0.5rem 0.75rem", border: "1px solid var(--ht-border-crisp)", borderRadius: 10 }}
          />
          <button type="submit" className="secondary-button" disabled={reportMut.isPending}>
            Gửi báo cáo
          </button>
        </form>
      )}

      {confirmDelete && (
        <Dialog open={confirmDelete} onClose={() => { if (!deletePostMut.isPending) setConfirmDelete(false); }} titleId={`delete-post-${post.id}`}>
            <h3 id={`delete-post-${post.id}`} style={{ marginTop: 0 }}>Xóa bài viết này?</h3>
            <p>Hành động này không thể hoàn tác. Bạn chắc chắn muốn xóa &ldquo;{post.title}&rdquo;?</p>
            <div className="detail-actions" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="secondary-button" onClick={() => setConfirmDelete(false)}>
                Hủy
              </button>
              <button
                type="button"
                className="primary-button"
                style={{ marginTop: 0, background: "#c92a2a", color: "#fff" }}
                disabled={deletePostMut.isPending}
                onClick={() => deletePostMut.mutate()}
              >
                Xác nhận xóa
              </button>
            </div>
        </Dialog>
      )}

      {showComments && (
        <div className="post-comments-box">
          {commentsQuery.isLoading && <p role="status">Đang tải bình luận…</p>}
          {!commentsQuery.isLoading && !commentsQuery.error && commentsQuery.data?.length === 0 && (
            <p style={{ color: "var(--ht-ink-muted)", fontSize: "0.88rem" }}>Chưa có bình luận nào. Hãy là người đầu tiên chia sẻ!</p>
          )}
          {commentsQuery.data?.map((comment) => (
            <div key={comment.id} className="comment-item">
              <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                <strong style={{ fontSize: "0.86rem" }}>{comment.author?.fullName || "Thành viên"}</strong>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button
                    type="button"
                    className="nav-btn"
                    style={{ fontSize: "0.78rem" }}
                    onClick={() => { if (requireLogin()) setReplyToId(comment.id); }}
                  >
                    Trả lời
                  </button>
                  {(comment.isOwner || (user && user.id === comment.author?.id)) && (
                    <button
                      type="button"
                      className="nav-btn"
                      style={{ fontSize: "0.78rem", color: "#c92a2a" }}
                      onClick={() => deleteCommentMut.mutate(comment.id)}
                    >
                      Xóa
                    </button>
                  )}
                </div>
              </div>
              {comment.body && <p style={{ margin: "0.3rem 0 0", fontSize: "0.9rem", whiteSpace: "pre-wrap" }}>{comment.body}</p>}
              {comment.images && comment.images.length > 0 && (
                <div className="comment-gallery">
                  {comment.images
                    .map((img) => ({ url: safeImageUrl(img.url), alt: img.altText || "Ảnh bình luận" }))
                    .filter((img) => Boolean(img.url))
                    .map((img, i) => (
                      <a key={`${img.url}-${i}`} href={img.url} target="_blank" rel="noreferrer">
                        <img src={img.url} alt={img.alt} decoding="async" loading="lazy" />
                      </a>
                    ))}
                </div>
              )}
              {comment.replies && comment.replies.length > 0 && (
                <div className="comment-replies">
                  {comment.replies.map((reply) => (
                    <div key={reply.id} style={{ marginBottom: "0.4rem" }}>
                      <strong style={{ fontSize: "0.82rem" }}>{reply.author?.fullName || "Thành viên"}</strong>
                      {reply.body && <p style={{ margin: "0.2rem 0 0", fontSize: "0.86rem", whiteSpace: "pre-wrap" }}>{reply.body}</p>}
                      {reply.images && reply.images.length > 0 && (
                        <div className="comment-gallery">
                          {reply.images
                            .map((img) => ({ url: safeImageUrl(img.url), alt: img.altText || "Ảnh phản hồi" }))
                            .filter((img) => Boolean(img.url))
                            .map((img, i) => (
                              <a key={`${img.url}-${i}`} href={img.url} target="_blank" rel="noreferrer">
                                <img src={img.url} alt={img.alt} decoding="async" loading="lazy" />
                              </a>
                            ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}

          <form onSubmit={handleCommentSubmit} className="comment-composer">
            <div className="comment-composer-row">
              <label htmlFor={`comment-input-${post.id}`} className="sr-only">
                Viết bình luận
              </label>
              <input
                id={`comment-input-${post.id}`}
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                maxLength={1000}
                placeholder={replyToId ? "Viết phản hồi hoặc gửi ảnh..." : "Viết bình luận hoặc đính kèm ảnh..."}
                style={{ flex: 1, minWidth: 180, padding: "0.55rem 0.8rem", border: "1px solid var(--ht-border-crisp)", borderRadius: 999 }}
              />
              <label htmlFor={`comment-img-${post.id}`} className="comment-attach-label">
                <Camera size={14} aria-hidden="true" />
                <span>Ảnh</span>
              </label>
              <input
                id={`comment-img-${post.id}`}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                multiple
                className="sr-only"
                onChange={handleCommentFileChange}
              />
              {replyToId && (
                <button type="button" className="secondary-button" onClick={() => setReplyToId(null)}>
                  Hủy trả lời
                </button>
              )}
              <button type="submit" className="primary-button" style={{ marginTop: 0, padding: "0.55rem 1rem" }} disabled={commentMut.isPending}>
                Gửi
              </button>
            </div>
            {commentError && (
              <p role="alert" style={{ margin: 0, fontSize: "0.82rem", color: "var(--ht-status-danger-text)" }}>
                {commentError}
              </p>
            )}
            {commentPreviews.length > 0 && (
              <div className="upload-preview-grid">
                {commentPreviews.map((src, idx) => (
                  <div key={src} className="upload-preview-item">
                    <img src={src} alt={`Ảnh đính kèm ${idx + 1}`} />
                    <button
                      type="button"
                      className="upload-preview-remove"
                      aria-label={`Gỡ ảnh đính kèm ${idx + 1}`}
                      onClick={() => removeCommentFile(idx)}
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
          </form>
        </div>
      )}
    </article>
  );
}


