import type { Destination, Tour } from "./catalogApi";
import type { GuideSummary } from "./guidesApi";
import type { CommunityPost } from "./communityApi";

export interface GlobalSearchResult {
  tours: Tour[];
  destinations: Destination[];
  guides: GuideSummary[];
  communityPosts: CommunityPost[];
}

type SearchEnvelope = {
  data?: Partial<GlobalSearchResult>;
} & Partial<GlobalSearchResult>;

export async function fetchGlobalSearch(q: string, signal?: AbortSignal): Promise<GlobalSearchResult> {
  const trimmed = q.trim();
  if (!trimmed) {
    return { tours: [], destinations: [], guides: [], communityPosts: [] };
  }
  const res = await fetch(`/api/v1/search/?q=${encodeURIComponent(trimmed)}`, {
    credentials: "include",
    signal,
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    let detail = `Không thể tìm kiếm (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  const json = (await res.json()) as SearchEnvelope;
  const payload = json.data ?? json;
  return {
    tours: Array.isArray(payload.tours) ? payload.tours : [],
    destinations: Array.isArray(payload.destinations) ? payload.destinations : [],
    guides: Array.isArray(payload.guides) ? payload.guides : [],
    communityPosts: Array.isArray(payload.communityPosts) ? payload.communityPosts : [],
  };
}
