import { apiMutate, ensureCsrfToken } from "./authBookingApi";
import type { PaginationMeta, AssignedGuideSummary } from "./catalogApi";

export interface GuideCertification {
  id?: string;
  name: string;
  issuer?: string;
  issuedYear?: number | string;
  expiresAt?: string | null;
  credentialCode?: string;
}

export interface GuideReview {
  id: string;
  authorName?: string;
  rating: number;
  comment: string;
  tourTitle?: string;
  tourSlug?: string;
  createdAt?: string;
}

export interface GuideTourRef {
  id: string;
  slug: string;
  title: string;
  coverImageUrl?: string;
  destinationName?: string;
  startDate?: string;
  endDate?: string;
  basePriceVnd?: number;
  remainingSeats?: number;
  role?: string;
}

export interface GuideSummary {
  id: string;
  slug: string;
  fullName: string;
  title?: string;
  shortBio?: string;
  avatarUrl?: string;
  coverImageUrl?: string;
  operatingRegions: string[];
  languages: string[];
  experienceYears?: number;
  specialties: string[];
  completedTripsCount?: number;
  ratingAvg?: number | null;
  reviewCount?: number;
  verificationStatus?: string;
  isActive?: boolean;
}

export interface GuideProfile extends GuideSummary {
  canEdit?: boolean;
  images?: Array<{id:string;url:string;kind:"AVATAR"|"COVER"|"GALLERY"}>;
  bio?: string;
  skills?: string[];
  galleryUrls?: string[];
  certifications?: GuideCertification[];
  reviews?: GuideReview[];
  upcomingTours?: GuideTourRef[];
  completedTours?: GuideTourRef[];
}

export interface GuideListParams {
  region?: string;
  specialty?: string;
  language?: string;
  tourType?: string;
  minRating?: string;
  activeOnly?: string;
  q?: string;
  page?: number;
  pageSize?: number;
}

export interface GuidePageResult {
  items: GuideSummary[];
  meta: PaginationMeta;
}

export interface ManageGuidePayload {
  fullName: string;
  slug?: string;
  title?: string;
  shortBio?: string;
  bio?: string;
  avatarUrl?: string;
  coverImageUrl?: string;
  operatingRegions?: string[];
  languages?: string[];
  experienceYears?: number;
  skills?: string[];
  specialties?: string[];
  verificationStatus?: string;
  isActive?: boolean;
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

function normalizeSpecialties(raw: unknown): string[] {
  if (!Array.isArray(raw)) return [];
  return raw
    .map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const rec = item as { name?: unknown; slug?: unknown };
        if (typeof rec.name === "string" && rec.name) return rec.name;
        if (typeof rec.slug === "string" && rec.slug) return rec.slug;
      }
      return "";
    })
    .filter(Boolean);
}

function normalizeGuideSummary<T extends Partial<GuideSummary>>(raw: T): T & GuideSummary {
  return {
    ...raw,
    id: raw.id || "",
    slug: raw.slug || "",
    fullName: raw.fullName || "",
    operatingRegions: Array.isArray(raw.operatingRegions) ? raw.operatingRegions : [],
    languages: Array.isArray(raw.languages) ? raw.languages : [],
    specialties: normalizeSpecialties((raw as { specialties?: unknown }).specialties),
  };
}

export async function fetchGuides(params: GuideListParams = {}, signal?: AbortSignal): Promise<GuidePageResult> {
  const sp = new URLSearchParams();
  for (const key of ["region", "specialty", "language", "tourType", "minRating", "activeOnly", "q"] as const) {
    if (params[key]) sp.set(key, params[key]!);
  }
  if (params.page && params.page > 1) sp.set("page", String(params.page));
  if (params.pageSize) sp.set("pageSize", String(params.pageSize));
  const qs = sp.toString();
  const env = await getJson<Envelope<GuideSummary[]>>(`/guides/${qs ? `?${qs}` : ""}`, signal);
  const rawItems = Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
  const items = rawItems.map((item) => normalizeGuideSummary(item));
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

export async function fetchGuideProfile(slug: string, signal?: AbortSignal): Promise<GuideProfile> {
  const env = await getJson<Envelope<GuideProfile> & Partial<GuideProfile>>(
    `/guides/${encodeURIComponent(slug)}/`,
    signal,
  );
  const data = env.data ?? (env as GuideProfile);
  if (!data || !data.id) throw new Error("Không tìm thấy hồ sơ hướng dẫn viên.");
  return normalizeGuideSummary(data);
}

export async function fetchDepartureGuides(departureId: string, signal?: AbortSignal): Promise<AssignedGuideSummary[]> {
  const env = await getJson<Envelope<AssignedGuideSummary[]>>(
    `/departures/${encodeURIComponent(departureId)}/guides/`,
    signal,
  );
  const items = Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
  return items.map((g) => ({
    ...g,
    specialties: normalizeSpecialties((g as { specialties?: unknown }).specialties),
  }));
}

export async function fetchManageGuides(q = "", signal?: AbortSignal): Promise<GuideProfile[]> {
  const qs = q ? `?q=${encodeURIComponent(q)}` : "";
  const env = await getJson<Envelope<GuideProfile[]>>(`/guides/manage/${qs}`, signal);
  const items = Array.isArray(env.data) ? env.data : Array.isArray(env.results) ? env.results : [];
  return items.map((g) => normalizeGuideSummary(g));
}

export async function createManageGuide(payload: ManageGuidePayload): Promise<GuideProfile> {
  const res = await apiMutate<Envelope<GuideProfile> & Partial<GuideProfile>>("/guides/manage/", "POST", payload);
  return (res.data ?? res) as GuideProfile;
}

export async function updateManageGuide(id: string, payload: Partial<ManageGuidePayload>): Promise<GuideProfile> {
  const res = await apiMutate<Envelope<GuideProfile> & Partial<GuideProfile>>(
    `/guides/manage/${encodeURIComponent(id)}/`,
    "PATCH",
    payload,
  );
  return (res.data ?? res) as GuideProfile;
}

export async function deleteManageGuide(id: string): Promise<void> {
  const csrf = await ensureCsrfToken();
  const res = await fetch(`/api/v1/guides/manage/${encodeURIComponent(id)}/`, {
    method: "DELETE",
    credentials: "include",
    headers: csrf ? { "X-CSRFToken": csrf, Accept: "application/json" } : { Accept: "application/json" },
  });
  if (!res.ok) {
    let detail = `Không thể xóa hướng dẫn viên (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
}

export async function assignGuideToDeparture(
  departureId: string,
  payload: { guideId: string; role?: string },
): Promise<AssignedGuideSummary> {
  const res = await apiMutate<Envelope<AssignedGuideSummary> & Partial<AssignedGuideSummary>>(
    `/departures/${encodeURIComponent(departureId)}/guides/assign/`,
    "POST",
    payload,
  );
  return (res.data ?? res) as AssignedGuideSummary;
}

export async function unassignGuideFromDeparture(departureId: string, assignmentId: string): Promise<void> {
  const csrf = await ensureCsrfToken();
  const res = await fetch(
    `/api/v1/departures/${encodeURIComponent(departureId)}/guides/${encodeURIComponent(assignmentId)}/`,
    {
      method: "DELETE",
      credentials: "include",
      headers: csrf ? { "X-CSRFToken": csrf, Accept: "application/json" } : { Accept: "application/json" },
    },
  );
  if (!res.ok) {
    let detail = `Không thể gỡ phân công (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
}

export async function fetchMyGuideProfile(signal?: AbortSignal): Promise<GuideProfile | null> {
  const result=await getJson<{data:GuideProfile|null}>('/guides/me/',signal);
  return result.data ? normalizeGuideSummary(result.data) : null;
}
export async function saveMyGuideProfile(payload:Partial<ManageGuidePayload>, exists:boolean):Promise<GuideProfile> {
  const result=await apiMutate<{data:GuideProfile}>('/guides/me/',exists?'PATCH':'POST',payload);
  return normalizeGuideSummary(result.data);
}
export async function uploadMyGuideImage(file:File,kind:'AVATAR'|'COVER'|'GALLERY') {
  const csrf=await ensureCsrfToken(); const body=new FormData();body.set('image',file);body.set('kind',kind);
  const response=await fetch('/api/v1/guides/me/images/',{method:'POST',credentials:'include',headers:csrf?{'X-CSRFToken':csrf}:{},body});
  const result=await response.json(); if(!response.ok)throw new Error(result.detail||'Không thể tải ảnh lên.');
  return result.data as {id:string;url:string;kind:string};
}
export async function deleteMyGuideImage(id:string):Promise<void> {
  const csrf=await ensureCsrfToken();const response=await fetch(`/api/v1/guides/me/images/${encodeURIComponent(id)}/`,{method:'DELETE',credentials:'include',headers:csrf?{'X-CSRFToken':csrf}:{}});
  if(!response.ok){const body=await response.json();throw new Error(body.detail||'Không thể xóa ảnh.');}
}
