import type { Tour } from "./catalogApi";

export interface AuthUser {
  id: string;
  email: string;
  role: string;
  fullName?: string;
  phone?: string;
  mfaEnabled?: boolean;
  email_verified_at?: string | null;
  avatarUrl?: string;
  profile?: { avatarUrl?: string; fullName: string; phone: string; birthDate?: string | null; marketingConsent: boolean; emergency_contact_name?: string; emergency_contact_phone?: string };
}

export interface BookingQuote {
  currency: string;
  adultUnitVnd: number;
  childUnitVnd: number;
  adultCount: number;
  childCount: number;
  guestCount: number;
  totalAmountVnd: number;
  discountAmountVnd: number;
  finalAmountVnd: number;
  subtotalAmountVnd: number;
  surchargeVnd: number;
  taxAmountVnd: number;
  depositAmountVnd: number;
  voucher?: { code: string } | null;
}

export interface BookingRecord {
  id: string;
  bookingCode: string;
  status: string;
  guestCount: number;
  totalAmountVnd: number;
  finalAmountVnd: number;
  holdExpiresAt?: string | null;
  priceSnapshot?: {
    tourTitle?: string;
    startDate?: string;
    endDate?: string;
    packageName?: string;
    discountAmountVnd?: number;
    depositAmountVnd?: number;
    voucher?: { code: string } | null;
  };
  createdAt: string;
  contactName?: string;
  contactEmail?: string;
  contactPhone?: string;
  policySnapshot?: Record<string, string | number | boolean>;
  guests?: BookingGuest[];
  history?: Array<{ status: string; reason: string; createdAt: string }>;
  payments?: PaymentRecord[];
  refunds?: RefundRecord[];
  paymentAvailable?: boolean;
  paymentSimulation?: boolean;
}

export interface BookingConfirmation {
  bookingCode: string;
  status: string;
  tourTitle: string;
  startDate?: string | null;
  endDate?: string | null;
  guestCount: number;
  finalAmountVnd: number;
  issuedAt: string;
  verificationToken: string;
  qrPayload: string;
  bookingId: string;
  contactName: string;
  contactEmail: string;
  contactPhone: string;
  guests: Array<{ fullName: string; age: number }>;
}

export interface PaymentRecord {
  id: string;
  bookingId?: string;
  provider?: string;
  paymentCode: string;
  amountDueVnd: number;
  amountPaidVnd: number;
  currency?: string;
  isDeposit: boolean;
  status: string;
  checkoutUrl?: string;
  createdAt: string;
}

export interface RefundRecord {
  id: string;
  amountVnd: number;
  status: string;
  reason: string;
  providerRefundRef?: string;
  createdAt: string;
}

export interface BookingGuest {
  fullName: string;
  age: number;
  guardianName?: string;
  guardianConsentConfirmed?: boolean;
}

export interface HoldPayload {
  departureId: string;
  packageId?: string | null;
  guests: BookingGuest[];
  contactName: string;
  contactEmail: string;
  contactPhone: string;
  termsAccepted: boolean;
  expectedAmountVnd: number;
  voucherCode?: string;
}

export class ApiError extends Error {
  constructor(message: string, public status: number, public code = '') { super(message); }
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp(`(^|;\\s*)${name}=([^;]*)`));
  return match ? decodeURIComponent(match[2]) : "";
}

export async function ensureCsrfToken(): Promise<string> {
  const existing = getCookie("ht_csrf") || getCookie("csrftoken");
  if (existing) return existing;
  const res = await fetch("/api/v1/auth/csrf/", { credentials: "include" });
  if (res.ok) {
    const data = await res.json();
    return data.csrfToken || data.csrf_token || getCookie("ht_csrf") || "";
  }
  return "";
}

export async function apiMutate<T>(path: string, method: string, body?: unknown, idempotencyKey?: string): Promise<T> {
  const csrf = await ensureCsrfToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  if (csrf) headers["X-CSRFToken"] = csrf;
  if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;

  const res = await fetch(`/api/v1${path}`, {
    method,
    credentials: "include",
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(20_000),
  });
  if (!res.ok) {
    let detail = `API error (${res.status})`;
    let code = '';
    try {
      const err = await res.json();
      detail = err.detail || err.title || detail;
      code = err.code || '';
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status, code);
  }
  return res.json() as Promise<T>;
}

export async function fetchMe(): Promise<AuthUser | null> {
  const res = await fetch("/api/v1/auth/me/", { credentials: "include", headers: { Accept: "application/json" } });
  if (res.status === 401 || res.status === 403) return null;
  if (!res.ok) throw new Error("Không thể kiểm tra phiên đăng nhập.");
  const json = await res.json();
  return json.data || json;
}

export async function loginUser(email: string, password: string): Promise<AuthUser> {
  const json = await apiMutate<{ data: AuthUser }>("/auth/login/", "POST", { email, password });
  return json.data;
}

export async function registerUser(email: string, password: string, fullName: string, phone: string): Promise<AuthUser> {
  const json = await apiMutate<{ data: AuthUser }>("/auth/register/", "POST", {
    email,
    password,
    fullName,
    phone,
  });
  return json.data;
}

export async function logoutUser(): Promise<void> {
  await apiMutate("/auth/logout/", "POST");
}

export async function fetchFavorites(): Promise<Tour[]> {
  const res = await fetch("/api/v1/me/favorites/", { credentials: "include", headers: { Accept: "application/json" } });
  if (!res.ok) throw new Error("Không thể tải danh sách yêu thích.");
  const json = await res.json();
  return json.results || json.data || [];
}

export async function addFavorite(tourId: string): Promise<void> {
  await apiMutate("/me/favorites/", "POST", { tourId });
}

export async function removeFavorite(tourId: string): Promise<void> {
  await apiMutate(`/me/favorites/${encodeURIComponent(tourId)}/`, "DELETE");
}

export async function fetchQuote(
  departureId: string,
  guests: BookingGuest[],
  packageId?: string,
  voucherCode?: string,
): Promise<BookingQuote> {
  const json = await apiMutate<{ data: BookingQuote }>("/bookings/quote/", "POST", {
    departureId,
    packageId: packageId || null,
    guests,
    voucherCode: voucherCode || '',
  });
  return json.data;
}

export async function createBookingHold(
  payload: HoldPayload,
  idempotencyKey: string,
): Promise<BookingRecord> {
  const json = await apiMutate<{ data: BookingRecord }>("/bookings/holds/", "POST", payload, idempotencyKey);
  return json.data;
}

export async function fetchMyBookings(): Promise<BookingRecord[]> {
  const res = await fetch("/api/v1/me/bookings/", { credentials: "include", headers: { Accept: "application/json" } });
  if (!res.ok) throw new Error("Không thể tải danh sách đơn đặt tour.");
  const json = await res.json();
  return json.results || json.data || [];
}

export async function fetchBooking(id: string, signal?: AbortSignal): Promise<BookingRecord> {
  const response = await fetch(`/api/v1/bookings/${encodeURIComponent(id)}/`, { credentials: 'include', signal, headers: { Accept: 'application/json' } });
  if (!response.ok) throw new Error('Không thể tải đơn đặt tour này.');
  return (await response.json()).data;
}

export async function fetchBookingConfirmation(id: string, signal?: AbortSignal): Promise<BookingConfirmation> {
  const response = await fetch(`/api/v1/bookings/${encodeURIComponent(id)}/confirmation/`, {
    credentials: 'include', signal, headers: { Accept: 'application/json' },
  });
  if (!response.ok) throw new Error('Chưa thể cấp phiếu xác nhận cho đơn này.');
  return (await response.json()).data;
}


export async function initiatePayment(bookingId: string, payDeposit = false, idempotencyKey?: string): Promise<PaymentRecord> {
  const json = await apiMutate<{ data: PaymentRecord }>(
    "/payments/initiate/",
    "POST",
    { bookingId, payDeposit },
    idempotencyKey,
  );
  return json.data;
}

export async function simulateSandboxPaymentWebhook(
  paymentCode: string,
  outcome: "SUCCEEDED" | "FAILED" | "MISMATCH" = "SUCCEEDED",
): Promise<{ bookingStatus: string; paymentStatus: string; outcome: string }> {
  const json = await apiMutate<{ data: { bookingStatus: string; paymentStatus: string; outcome: string } }>(
    "/payments/sandbox/simulate/",
    "POST",
    { paymentCode, outcome },
  );
  return json.data;
}

export async function cancelBooking(
  bookingId: string,
  reason = "",
): Promise<{ bookingId: string; status: string; refundPercent: number | null; expectedRefundVnd: number; refundReviewRequired: boolean }> {
  const json = await apiMutate<{
    data: { bookingId: string; status: string; refundPercent: number | null; expectedRefundVnd: number; refundReviewRequired: boolean };
  }>(`/bookings/${encodeURIComponent(bookingId)}/cancel/`, "POST", { reason });
  return json.data;
}
