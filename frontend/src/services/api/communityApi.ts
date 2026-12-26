import { apiMutate, ensureCsrfToken } from "./authBookingApi";
import type { PaginationMeta } from "./catalogApi";

export interface CommunityAuthor {
  id: string;
  fullName: string;
  avatarUrl?: string;
  role?: string;
  isFollowing?: boolean;
}

export interface CommunityPostImage {
  id?: string;
  url: string;
  altText?: string;
}

export type ReactionKind = "LIKE" | "LOVE" | "CARE" | "HAHA" | "WOW" | "SAD" | "ANGRY";

export interface CommunityPost {
  id: string;
  title: string;
  body: string;
  topic?: string;
  hashtags?: string[];
  status: string;
  moderationReason?: string;
  author: CommunityAuthor;
  destination?: { id: string; slug: string; name: string } | null;
  tour?: { id: string; slug: string; title: string } | null;
  images?: CommunityPostImage[];
  imageUrls?: string[];
  likesCount: number;
  commentsCount: number;
  bookmarksCount?: number;
  isLiked?: boolean;
  reactionKind?: ReactionKind | null;
  isBookmarked?: boolean;
  isOwner?: boolean;
  createdAt: string;
  updatedAt?: string;
}

export interface CommunityComment {
  id: string;
  postId?: string;
  parentId?: string | null;
  body: string;
  images?: CommunityPostImage[];
  author: CommunityAuthor;
  isOwner?: boolean;
  createdAt: string;
  replies?: CommunityComment[];
}

export interface CommunityReport {
  id: string;
  postId: string;
  postTitle?: string;
  commentId?: string | null;
  reason: string;
  status: string;
  reporterName?: string;
  createdAt: string;
}

export interface CommunityPostsParams {
  tab?: "latest" | "featured" | "following";
  topic?: string;
  mine?: boolean;
  bookmarked?: boolean;
  q?: string;
  postId?: string;
  page?: number;
  pageSize?: number;
}

export interface CommunityPostsResult {
  items: CommunityPost[];
  meta: PaginationMeta;
}

type Envelope<T> = {
  data?: T;
  results?: T;
  meta?: Partial<PaginationMeta>;
};

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    credentials: "include",
    signal,
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    let detail = `Không thể tải dữ liệu (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

async function deleteNoBody(path: string): Promise<void> {
  const csrf = await ensureCsrfToken();
  const res = await fetch(`/api/v1${path}`, {
    method: "DELETE",
    credentials: "include",
    headers: csrf ? { "X-CSRFToken": csrf, Accept: "application/json" } : { Accept: "application/json" },
  });
  if (!res.ok) {
    let detail = `Thao tác thất bại (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
}

function normalizePost(raw: CommunityPost & { likedByMe?: boolean; bookmarkedByMe?: boolean; followingAuthor?: boolean }): CommunityPost {
  return {
    ...raw,
    isLiked: raw.isLiked ?? raw.likedByMe ?? false,
    isBookmarked: raw.isBookmarked ?? raw.bookmarkedByMe ?? false,
    author: {
      ...raw.author,
      isFollowing: raw.author?.isFollowing ?? raw.followingAuthor ?? false,
    },
  };
}

function buildCommentTree(rawComments: CommunityComment[]): CommunityComment[] {
  const byId = new Map<string, CommunityComment>();
  const roots: CommunityComment[] = [];
  for (const c of rawComments) {
    byId.set(c.id, { ...c, replies: Array.isArray(c.replies) ? [...c.replies] : [] });
  }
  for (const c of byId.values()) {
    if (c.parentId && byId.has(c.parentId)) {
      const parent = byId.get(c.parentId)!;
      if (!parent.replies!.some((r) => r.id === c.id)) {
        parent.replies!.push(c);
      }
    } else {
      roots.push(c);
    }
  }
  return roots;
}

export async function fetchCommunityPosts(
  params: CommunityPostsParams = {},
  signal?: AbortSignal,
): Promise<CommunityPostsResult> {
  const sp = new URLSearchParams();
  if (params.tab) sp.set("tab", params.tab);
  if (params.topic) sp.set("topic", params.topic);
  if (params.mine) sp.set("mine", "true");
  if (params.bookmarked) sp.set("bookmarked", "true");
  if (params.q) sp.set("q", params.q);
  if (params.postId) sp.set("post", params.postId);
  if (params.page && params.page > 1) sp.set("page", String(params.page));
  if (params.pageSize) sp.set("pageSize", String(params.pageSize));
  const qs = sp.toString();
  const env = await getJson<Envelope<CommunityPost[]>>(`/community/posts/${qs ? `?${qs}` : ""}`, signal);
  const rawItems = Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
  const items = rawItems.map((item) => normalizePost(item));
  return {
    items,
    meta: {
      page: env.meta?.page ?? params.page ?? 1,
      pageSize: env.meta?.pageSize ?? params.pageSize ?? 12,
      totalItems: env.meta?.totalItems ?? items.length,
      totalPages: env.meta?.totalPages ?? 1,
    },
  };
}

export async function createCommunityPost(formData: FormData): Promise<CommunityPost> {
  const csrf = await ensureCsrfToken();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (csrf) headers["X-CSRFToken"] = csrf;
  const res = await fetch("/api/v1/community/posts/", {
    method: "POST",
    credentials: "include",
    headers,
    body: formData,
  });
  if (!res.ok) {
    let detail = `Không thể đăng bài (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  const env = (await res.json()) as Envelope<CommunityPost> & Partial<CommunityPost>;
  return (env.data ?? env) as CommunityPost;
}

export async function updateCommunityPost(id: string, payload: FormData | Record<string, unknown>): Promise<CommunityPost> {
  if (payload instanceof FormData) {
    const csrf = await ensureCsrfToken();
    const headers: Record<string, string> = { Accept: "application/json" };
    if (csrf) headers["X-CSRFToken"] = csrf;
    const res = await fetch(`/api/v1/community/posts/${encodeURIComponent(id)}/`, {
      method: "PATCH",
      credentials: "include",
      headers,
      body: payload,
    });
    if (!res.ok) {
      let detail = `Không thể cập nhật bài viết (${res.status})`;
      try {
        const body = await res.json();
        detail = body.detail || detail;
      } catch {
        /* ignore */
      }
      throw new Error(detail);
    }
    const env = (await res.json()) as Envelope<CommunityPost> & Partial<CommunityPost>;
    return (env.data ?? env) as CommunityPost;
  }
  const env = await apiMutate<Envelope<CommunityPost> & Partial<CommunityPost>>(
    `/community/posts/${encodeURIComponent(id)}/`,
    "PATCH",
    payload,
  );
  return (env.data ?? env) as CommunityPost;
}

export async function deleteCommunityPost(id: string): Promise<void> {
  await deleteNoBody(`/community/posts/${encodeURIComponent(id)}/`);
}

export async function fetchPostComments(postId: string, signal?: AbortSignal): Promise<CommunityComment[]> {
  const env = await getJson<Envelope<CommunityComment[]>>(
    `/community/posts/${encodeURIComponent(postId)}/comments/`,
    signal,
  );
  const items = Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
  return buildCommentTree(items);
}

export async function createPostComment(
  postId: string,
  body: string,
  parentId?: string | null,
  images?: File[],
): Promise<CommunityComment> {
  if (images && images.length > 0) {
    const csrf = await ensureCsrfToken();
    const fd = new FormData();
    fd.set("body", body);
    if (parentId) fd.set("parentId", parentId);
    images.forEach((file) => fd.append("images", file));
    const headers: Record<string, string> = { Accept: "application/json" };
    if (csrf) headers["X-CSRFToken"] = csrf;
    const res = await fetch(`/api/v1/community/posts/${encodeURIComponent(postId)}/comments/`, {
      method: "POST",
      credentials: "include",
      headers,
      body: fd,
    });
    if (!res.ok) {
      let detail = `Không thể gửi bình luận (${res.status})`;
      try {
        const err = await res.json();
        detail = err.detail || err.title || detail;
      } catch {
        /* ignore */
      }
      throw new Error(detail);
    }
    const env = (await res.json()) as Envelope<CommunityComment> & Partial<CommunityComment>;
    return (env.data ?? env) as CommunityComment;
  }
  const env = await apiMutate<Envelope<CommunityComment> & Partial<CommunityComment>>(
    `/community/posts/${encodeURIComponent(postId)}/comments/`,
    "POST",
    { body, parentId: parentId || undefined },
  );
  return (env.data ?? env) as CommunityComment;
}

export async function deletePostComment(commentId: string): Promise<void> {
  await deleteNoBody(`/community/comments/${encodeURIComponent(commentId)}/`);
}

export async function togglePostReaction(postId: string, currentlyLiked: boolean, kind: ReactionKind = "LIKE"): Promise<void> {
  if (currentlyLiked) {
    await deleteNoBody(`/community/posts/${encodeURIComponent(postId)}/reactions/`);
  } else {
    await apiMutate(`/community/posts/${encodeURIComponent(postId)}/reactions/`, "POST", { kind });
  }
}

export async function togglePostBookmark(postId: string, currentlyBookmarked: boolean): Promise<void> {
  if (currentlyBookmarked) {
    await deleteNoBody(`/community/posts/${encodeURIComponent(postId)}/bookmarks/`);
  } else {
    await apiMutate(`/community/posts/${encodeURIComponent(postId)}/bookmarks/`, "POST", {});
  }
}

export async function reportCommunityContent(postId: string, reason: string, commentId?: string): Promise<void> {
  await apiMutate(`/community/posts/${encodeURIComponent(postId)}/reports/`, "POST", {
    reason,
    commentId: commentId || undefined,
  });
}

export async function toggleFollowUser(userId: string, currentlyFollowing: boolean): Promise<void> {
  if (currentlyFollowing) {
    await deleteNoBody(`/community/users/${encodeURIComponent(userId)}/follow/`);
  } else {
    await apiMutate(`/community/users/${encodeURIComponent(userId)}/follow/`, "POST", {});
  }
}

export async function fetchModerationPosts(status = "", signal?: AbortSignal): Promise<CommunityPost[]> {
  const qs = status ? `?status=${encodeURIComponent(status)}` : "";
  const env = await getJson<Envelope<CommunityPost[]>>(`/community/moderation/posts/${qs}`, signal);
  return Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
}

export async function moderateCommunityPost(
  postId: string,
  action: "APPROVE" | "REJECT" | "HIDE" | "RESTORE",
  reason: string,
): Promise<void> {
  await apiMutate(`/community/moderation/posts/${encodeURIComponent(postId)}/action/`, "POST", { action, reason });
}

export async function fetchModerationReports(signal?: AbortSignal): Promise<CommunityReport[]> {
  const env = await getJson<Envelope<CommunityReport[]>>("/community/moderation/reports/", signal);
  return Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
}

export async function resolveCommunityReport(reportId: string, resolution: string): Promise<void> {
  await apiMutate(`/community/moderation/reports/${encodeURIComponent(reportId)}/resolve/`, "POST", { resolution });
}

