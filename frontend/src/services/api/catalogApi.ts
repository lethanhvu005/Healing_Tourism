export interface Destination {
  latitude?: string | null;
  longitude?: string | null;
  id: string;
  name: string;
  slug: string;
  province: string;
  region?: string;
  summary: string;
  description: string;
  heroImageUrl?: string;
  hero_image_url?: string;
  isVerifiedSafe?: boolean;
  isDemoData?: boolean;
}

export interface Activity {
  id: string;
  name: string;
  slug: string;
  iconName?: string;
  summary?: string;
  isDemoData?: boolean;
}

export interface TourPackage {
  id: string;
  name: string;
  code: string;
  adultPriceVnd: number;
  childPriceVnd: number;
  conditions?: string;
  min_party_size?: number;
  max_party_size?: number;
  min_age?: number;
  benefits?: string[];
  is_active?: boolean;
}

export interface TourDeparture {
  departureId: string;
  startDate: string;
  endDate: string;
  status: string;
  remainingSeats: number;
  bookingCutoffAt?: string | null;
}

export interface TourItinerary {
  id: string;
  dayNumber: number;
  title: string;
  description: string;
  mealsIncluded?: string;
  accommodationInfo?: string;
}

export interface Tour {
  activities?: Activity[];
  id: string;
  title: string;
  slug: string;
  summary: string;
  description?: string;
  basePriceVnd: number;
  durationDays: number;
  durationNights?: number;
  fitness_level?: string;
  min_age?: number;
  max_age?: number;
  cancellation_policy?: string;
  weather_policy?: string;
  insurance_info?: string;
  verifiedRatingAvg?: number;
  verifiedReviewCount?: number;
  destination: Destination;
  coverImage?: { url: string; altText: string };
  itineraries?: TourItinerary[];
  packages?: TourPackage[];
  departures?: TourDeparture[];
  max_group_size?: number;
  safetyRequirements?: {
    verifiedOrganizer?: boolean;
    supervisorRatio?: string;
    insuranceIncluded?: boolean;
    weatherAlertActive?: boolean;
    emergencyContact?: string;
    medicalDisclaimer?: string;
  } | null;
  nextOpenDeparture?: { id?: string; departureId?: string; startDate: string; endDate?: string; remainingSeats: number } | null;
  isDemoData?: boolean;
}

export interface HomeOverview {
  tourCount: number;
  destinationCount: number;
  activityCount: number;
  reviewCount: number;
  ratingAvg: number | null;
  reviews: { id: string; rating: number; comment: string; tourTitle: string; tourSlug: string; destinationName: string }[];
}

export async function fetchHomeOverview(signal?: AbortSignal): Promise<HomeOverview> {
  const result = await request<{ data: HomeOverview }>("/catalog/home/", signal);
  return result.data;
}

export interface TourQueryParams {
  q?: string;
  destination?: string;
  activity?: string;
  fitnessLevel?: string;
  minPriceVnd?: string;
  maxPriceVnd?: string;
  sort?: string;
  page?: number;
  pageSize?: number;
}

export interface PaginationMeta {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}

export interface TourPageResult {
  items: Tour[];
  meta: PaginationMeta;
  emptyState: boolean;
}

type ApiEnvelope<T> = {
  data?: T;
  results?: T;
  meta?: Partial<PaginationMeta>;
  empty_state?: boolean;
};

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    credentials: "include",
    signal,
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    let detail = `API request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* Non-JSON error response. */
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export async function fetchToursPage(params: TourQueryParams = {}, signal?: AbortSignal): Promise<TourPageResult> {
  const sp = new URLSearchParams();
  if (params.q) sp.set("q", params.q);
  if (params.destination) sp.set("destination", params.destination);
  if (params.activity) sp.set("activity", params.activity);
  if (params.fitnessLevel) sp.set("fitnessLevel", params.fitnessLevel);
  if (params.minPriceVnd) sp.set("minPriceVnd", params.minPriceVnd);
  if (params.maxPriceVnd) sp.set("maxPriceVnd", params.maxPriceVnd);
  if (params.sort) sp.set("sort", params.sort);
  if (params.page && params.page > 1) sp.set("page", String(params.page));
  if (params.pageSize) sp.set("pageSize", String(params.pageSize));

  const qs = sp.toString();
  const envelope = await request<ApiEnvelope<Tour[]>>(`/catalog/tours/${qs ? `?${qs}` : ""}`, signal);
  const items = Array.isArray(envelope.data)
    ? envelope.data
    : Array.isArray(envelope.results)
      ? envelope.results
      : [];
  const meta: PaginationMeta = {
    page: envelope.meta?.page ?? params.page ?? 1,
    pageSize: envelope.meta?.pageSize ?? params.pageSize ?? 12,
    totalItems: envelope.meta?.totalItems ?? items.length,
    totalPages: envelope.meta?.totalPages ?? 1,
  };
  return {
    items,
    meta,
    emptyState: Boolean(envelope.empty_state ?? items.length === 0),
  };
}

export async function fetchTours(search: string, signal?: AbortSignal): Promise<Tour[]> {
  const query = search ? `?q=${encodeURIComponent(search)}` : "";
  const envelope = await request<ApiEnvelope<Tour[]>>(`/catalog/tours/${query}`, signal);
  return Array.isArray(envelope.data)
    ? envelope.data
    : Array.isArray(envelope.results)
      ? envelope.results
      : [];
}

export async function fetchTour(slug: string, signal?: AbortSignal): Promise<Tour> {
  const envelope = await request<ApiEnvelope<Tour>>(`/catalog/tours/${encodeURIComponent(slug)}/`, signal);
  if (!envelope.data) throw new Error("Tour response is empty.");
  return envelope.data;
}

export async function fetchDestinations(signal?: AbortSignal): Promise<Destination[]> {
  const envelope = await request<ApiEnvelope<Destination[]>>("/catalog/destinations/", signal);
  return Array.isArray(envelope.data)
    ? envelope.data
    : Array.isArray(envelope.results)
      ? envelope.results
      : [];
}

export async function fetchDestination(
  slug: string,
  signal?: AbortSignal,
): Promise<Destination & { tours?: Tour[] }> {
  const envelope = await request<ApiEnvelope<Destination & { tours?: Tour[] }>>(
    `/catalog/destinations/${encodeURIComponent(slug)}/`,
    signal,
  );
  if (!envelope.data) throw new Error("Destination response is empty.");
  return envelope.data;
}

export async function fetchActivities(signal?: AbortSignal): Promise<Activity[]> {
  const envelope = await request<ApiEnvelope<Activity[]>>("/catalog/activities/", signal);
  return Array.isArray(envelope.data)
    ? envelope.data
    : Array.isArray(envelope.results)
      ? envelope.results
      : [];
}
