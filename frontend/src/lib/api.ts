/**
 * Healing Tourism — Typed REST API Client (/api/v1/*)
 * - Connects to Django REST Framework backend with credentials: 'include'
 * - Automatic X-CSRFToken & X-Correlation-Id headers
 * - Supports Idempotency-Key for atomic booking holds, payments, cancellations & refunds
 * - Standardized RFC 7807 Problem Details error handling
 * - Integer VND currency formatting (Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }))
 * - Graceful Labeled Demo Fallback ([Chế độ Demo / Offline Fallback]) when API is offline
 */

export type UserRole = 'GUEST' | 'CUSTOMER' | 'PARTNER' | 'STAFF' | 'ADMIN' | 'SUPER_ADMIN';

export type FitnessLevel = 'EASY' | 'MODERATE' | 'CHALLENGING' | 'EXTREME';

export type BookingStatus =
  | 'PENDING_PAYMENT'
  | 'PENDING_CONFIRMATION'
  | 'CONFIRMED'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'EXPIRED'
  | 'FAILED'
  | 'EXCEPTION_RECONCILE';

export interface Rfc7807Problem {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance?: string;
  errorCode: string;
  correlationId?: string;
  timestamp?: string;
  fieldErrors?: Array<{ field: string; message: string; code?: string }>;
}

export class ApiProblemError extends Error {
  public readonly problem: Rfc7807Problem;

  constructor(problem: Rfc7807Problem) {
    super(problem.detail || problem.title);
    this.name = 'ApiProblemError';
    this.problem = problem;
  }
}

export interface TourPackageItem {
  id: string;
  code: string;
  name: string;
  description: string;
  adultPriceVnd: number;
  childPriceVnd: number;
  infantPriceVnd: number;
  singleSupplementVnd: number;
  inclusions: string[];
}

export interface TourDepartureItem {
  departureId: string;
  startDate: string;
  endDate: string;
  maxCapacity: number;
  confirmedSeats: number;
  activeHoldSeats: number;
  remainingSeats: number;
  status: 'OPEN' | 'SOLD_OUT' | 'CUTOFF_PASSED' | 'CANCELLED_WEATHER';
  bookingCutoffAt: string;
  priceModifierVnd: number;
}

export interface TourSafetyRequirements {
  fitnessLevel: FitnessLevel;
  minAge: number;
  maxAge: number;
  requireGuardianConsent: boolean;
  swimmingRequired: boolean;
  insuranceIncluded: boolean;
  insuranceCoverageVnd: number;
  guideToGuestRatio: string;
  healthContraindications: string;
  weatherCancellationPolicy: string;
  medicalDisclaimer: string;
}

export interface TourItineraryDay {
  dayNumber: number;
  title: string;
  summary: string;
  mealsIncluded: string;
  accommodationInfo: string;
  safetyNotes: string;
}

export interface TourItem {
  id: string;
  code: string;
  title: string;
  slug: string;
  subtitle: string;
  destination: {
    name: string;
    slug: string;
    province: string;
    region: string;
  };
  primaryActivity: {
    name: string;
    slug: string;
  };
  durationDays: number;
  durationNights: number;
  basePriceVnd: number;
  verifiedRatingAvg: number;
  verifiedReviewCount: number;
  isDemoData: boolean;
  featured: boolean;
  partner: {
    id: string;
    companyName: string;
    travelLicenseNo: string;
    verificationStatus: 'VERIFIED' | 'PENDING';
  };
  safetySummary: {
    fitnessLevel: FitnessLevel;
    minAge: number;
    maxAge: number;
    requireGuardianConsent: boolean;
    organizerVerified: boolean;
  };
  safetyRequirements: TourSafetyRequirements;
  nextOpenDeparture: {
    departureId: string;
    startDate: string;
    remainingSeats: number;
  };
  coverImage: {
    url: string;
    altText: string;
    width: number;
    height: number;
  };
  galleryImages: Array<{ url: string; altText: string }>;
  itineraries: TourItineraryDay[];
  packages: TourPackageItem[];
  departures: TourDepartureItem[];
  inclusions: string[];
  exclusions: string[];
  cancellationTiers: Array<{ minDaysBeforeDeparture: number; refundPercent: number }>;
}

export interface DestinationItem {
  id: string;
  name: string;
  slug: string;
  province: string;
  region: 'Tây Bắc' | 'Đông Bắc' | 'Tây Nguyên' | 'Duyên Hải';
  shortDescription: string;
  bestSeason: string;
  altitudeMeters: number;
  activeTourCount: number;
  coverImageUrl: string;
  isSafetyVerified: boolean;
  isDemoData: boolean;
  hotspots: Array<{
    id: string;
    name: string;
    lat: number;
    lng: number;
    elevation: string;
    safetyNote: string;
    isSafetyVerifiedPoi: boolean;
  }>;
}

export interface ActivityCategoryItem {
  id: string;
  name: string;
  slug: string;
  tagline: string;
  description: string;
  fitnessRecommendation: FitnessLevel;
  equipmentChecklist: string[];
  safetyStandard: string;
  activeTourCount: number;
  coverImageUrl: string;
}

export interface BlogPostItem {
  id: string;
  title: string;
  slug: string;
  category: string;
  excerpt: string;
  contentParagraphs: string[];
  authorName: string;
  publishedAt: string;
  readingMinutes: number;
  coverImageUrl: string;
  relatedTourSlugs: string[];
  isDemoData: boolean;
}

export interface ServerQuoteRequest {
  departureId: string;
  packageId: string;
  paymentPlan: 'FULL' | 'DEPOSIT_50';
  couponCode?: string;
  guests: Array<{
    guestType: 'ADULT' | 'CHILD' | 'INFANT';
    birthDate: string;
    singleRoomRequested: boolean;
  }>;
}

export interface ServerQuoteResponse {
  currency: 'VND';
  departureId: string;
  packageId: string;
  remainingSeatsSnapshot: number;
  isDemoFallback: boolean;
  eligibility: {
    isEligible: boolean;
    requiresGuardianConsent: boolean;
    minAge: number;
    maxAge: number;
    ineligibleReason?: string;
  };
  pricingBreakdown: {
    adultCount: number;
    adultUnitPriceVnd: number;
    childCount: number;
    childUnitPriceVnd: number;
    infantCount: number;
    infantUnitPriceVnd: number;
    singleSupplementTotalVnd: number;
    subtotalAmountVnd: number;
    discountAmountVnd: number;
    totalAmountVnd: number;
    dueNowAmountVnd: number;
    appliedCouponCode?: string;
  };
}

export interface CreateHoldPayload {
  tourSlug: string;
  departureId: string;
  packageId: string;
  paymentPlan: 'FULL' | 'DEPOSIT_50';
  couponCode?: string;
  contact: {
    fullName: string;
    email: string;
    phone: string;
  };
  healthDeclarationAccepted: boolean;
  policyTermsAccepted: boolean;
  guests: Array<{
    guestType: 'ADULT' | 'CHILD';
    fullName: string;
    birthDate: string;
    gender: 'FEMALE' | 'MALE' | 'OTHER';
    singleRoomRequested: boolean;
    dietaryNotes?: string;
    guardianName?: string;
    guardianPhone?: string;
    guardianRelationship?: string;
    guardianConsentAccepted?: boolean;
  }>;
}

export interface BookingRecord {
  bookingId: string;
  bookingCode: string;
  holdId: string;
  tourSlug: string;
  tourTitle: string;
  destinationName: string;
  partnerName: string;
  partnerLicenseNo: string;
  startDate: string;
  endDate: string;
  packageName: string;
  status: BookingStatus;
  paymentStatus: 'UNPAID' | 'INITIATED' | 'PAID' | 'LATE_RECONCILE' | 'REFUNDED';
  refundStatus: 'NONE' | 'REQUESTED' | 'UNDER_REVIEW' | 'APPROVED' | 'PROCESSED';
  holdStatus: 'ACTIVE' | 'CONVERTED' | 'EXPIRED' | 'RELEASED';
  holdExpiresAt: string;
  seatCount: number;
  currency: 'VND';
  subtotalAmountVnd: number;
  discountAmountVnd: number;
  totalAmountVnd: number;
  dueNowAmountVnd: number;
  paidAmountVnd: number;
  refundedAmountVnd: number;
  quotedRefundAmountVnd?: number;
  qrVerificationToken?: string;
  isDemoData: boolean;
  contact: {
    fullName: string;
    email: string;
    phone: string;
  };
  priceSnapshot: {
    capturedAtUtc: string;
    packageCode: string;
    adultUnitPriceVnd: number;
    childUnitPriceVnd: number;
    couponCode?: string;
    discountAmountVnd: number;
  };
  policySnapshot: {
    capturedAtUtc: string;
    minAge: number;
    maxAge: number;
    fitnessLevel: FitnessLevel;
    cancellationTiers: Array<{ minDaysBeforeDeparture: number; refundPercent: number }>;
    weatherForceMajeureRefundPercent: number;
  };
  statusHistory: Array<{
    status: BookingStatus;
    timestampUtc: string;
    note: string;
  }>;
}

/**
 * Formats an integer VND amount strictly in Vietnamese Dong (never float or USD).
 */
export function formatVnd(amountVnd: number | bigint): string {
  const safeInteger = typeof amountVnd === 'bigint' ? amountVnd : Math.round(Number(amountVnd) || 0);
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(safeInteger);
}

export function getCsrfToken(): string {
  if (typeof document === 'undefined' || !document.cookie) {
    return '';
  }
  const match = document.cookie
    .split(';')
    .map((part) => part.trim())
    .find((part) => part.startsWith('csrftoken=') || part.startsWith('ht_csrf='));
  if (!match) return '';
  return decodeURIComponent(match.split('=')[1] || '');
}

export function generateIdempotencyKey(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

export interface ApiRequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  idempotencyKey?: string;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { body, idempotencyKey, headers: customHeaders, ...rest } = options;
  const method = (rest.method || 'GET').toUpperCase();
  const headers = new Headers(customHeaders);

  headers.set('Accept', 'application/json');
  headers.set('X-Correlation-Id', generateIdempotencyKey());

  if (body !== undefined) {
    headers.set('Content-Type', 'application/json; charset=utf-8');
  }

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf) {
      headers.set('X-CSRFToken', csrf);
      headers.set('X-CSRF-Token', csrf);
    }
  }

  if (idempotencyKey) {
    headers.set('Idempotency-Key', idempotencyKey);
  }

  const url = path.startsWith('http') ? path : `/api/v1${path.startsWith('/') ? path : `/${path}`}`;
  const response = await fetch(url, {
    ...rest,
    method,
    headers,
    credentials: 'include',
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    let problem: Rfc7807Problem = {
      type: 'https://healingtourism.vn/problems/http-error',
      title: `Lỗi HTTP ${response.status}`,
      status: response.status,
      detail: `Yêu cầu tới ${url} không thành công (${response.status}).`,
      errorCode: response.status === 401 ? 'UNAUTHENTICATED' : response.status === 403 ? 'FORBIDDEN_ROLE' : 'HTTP_ERROR',
    };
    try {
      const parsed = (await response.json()) as Partial<Rfc7807Problem>;
      problem = { ...problem, ...parsed, status: parsed.status || response.status };
    } catch {
      // keep default problem details
    }
    throw new ApiProblemError(problem);
  }

  return (await response.json()) as T;
}

// ============================================================================
// LABELED DEMO / OFFLINE FALLBACK CATALOG ([Dữ liệu Demo])
// Uses ONLY local /assets/*.jpg images (Zero Unsplash / external CDN URLs)
// ============================================================================

export const DEMO_TOURS: TourItem[] = [
  {
    id: 'b10c92a4-3210-4f88-901a-44e12c880001',
    code: 'HT-DL-001',
    title: 'Hành Trình Chữa Lành Rừng Thông & Săn Mây Cầu Đất',
    slug: 'hanh-trinh-chua-lanh-rung-thong-san-may-cau-dat',
    subtitle: 'Thiền rừng (Shinrin-yoku), đón bình minh đồi chè Cầu Đất và nghỉ dưỡng Glamping sinh thái tại Đà Lạt',
    destination: { name: 'Đà Lạt', slug: 'da-lat', province: 'Lâm Đồng', region: 'Tây Nguyên' },
    primaryActivity: { name: 'Healing Tourism', slug: 'healing-tourism' },
    durationDays: 3,
    durationNights: 2,
    basePriceVnd: 3200000,
    verifiedRatingAvg: 4.9,
    verifiedReviewCount: 28,
    isDemoData: true,
    featured: true,
    partner: {
      id: 'pt-01',
      companyName: 'Dalat Forest Healing & Eco Retreats Co., Ltd',
      travelLicenseNo: '79-0412/2024/TCDL-GP LHQT',
      verificationStatus: 'VERIFIED',
    },
    safetySummary: {
      fitnessLevel: 'EASY',
      minAge: 6,
      maxAge: 70,
      requireGuardianConsent: true,
      organizerVerified: true,
    },
    safetyRequirements: {
      fitnessLevel: 'EASY',
      minAge: 6,
      maxAge: 70,
      requireGuardianConsent: true,
      swimmingRequired: false,
      insuranceIncluded: true,
      insuranceCoverageVnd: 100000000,
      guideToGuestRatio: '1 chuyên gia dẫn đường / 8 khách',
      healthContraindications: 'Không khuyến nghị cho khách có bệnh lý tim mạch cấp tính chưa kiểm soát ở độ cao >1.500m.',
      weatherCancellationPolicy: 'Hoàn 100% hoặc dời lịch miễn phí nếu cơ quan chức năng ban hành cảnh báo bão/sạt lở từ cấp độ 3.',
      medicalDisclaimer: 'Chương trình mang tính chất nghỉ dưỡng thư giãn tinh thần và kết nối thiên nhiên, không thay thế phác đồ chẩn đoán hay điều trị bệnh lý y khoa.',
    },
    nextOpenDeparture: {
      departureId: 'dep-dl-001',
      startDate: '2026-12-15',
      remainingSeats: 6,
    },
    coverImage: {
      url: '/assets/tea-hills-bg.jpg',
      altText: 'Đồi chè và rừng thông Đà Lạt trong sương sớm bình minh',
      width: 1200,
      height: 800,
    },
    galleryImages: [
      { url: '/assets/tea-hills-bg.jpg', altText: 'Đồi chè Cầu Đất sương sớm' },
      { url: '/assets/card-thumb.jpg', altText: 'Hồ Tuyền Lâm xanh ngọc bích' },
      { url: '/assets/alpine-inner.jpg', altText: 'Cung đường thông cổ thụ' },
    ],
    itineraries: [
      {
        dayNumber: 1,
        title: 'Đón đoàn tại Đà Lạt — Thiền Rừng Thông Tuyền Lâm & Trà Chiều Thảo Mộc',
        summary: 'Nhận lều Glamping tiêu chuẩn sinh thái, đi bộ chậm 3km dưới tán thông cổ thụ và thực hành hít thở chánh niệm.',
        mealsIncluded: 'Trưa, Tối (Thực dưỡng hữu cơ)',
        accommodationInfo: 'Khu Glamping Rừng Thông Tuyền Lâm (Lều 2 khách có sưởi ấm)',
        safetyNotes: 'Nhiệt độ tối giảm xuống 14°C, trang bị áo giữ nhiệt và giày đế bám.',
      },
      {
        dayNumber: 2,
        title: 'Săn Mây Bình Minh Đồi Chè Cầu Đất — Chèo SUP Hồ Tuyền Lâm Có Áo Phao',
        summary: 'Đón ánh bình minh lúc 05:15 tại đồi chè 1.650m, thưởng thức cà phê Arabica rang mộc và chèo SUP thư giãn.',
        mealsIncluded: 'Sáng, Trưa, Tối',
        accommodationInfo: 'Khu Glamping Rừng Thông Tuyền Lâm',
        safetyNotes: '100% khách mặc áo phao đạt chuẩn cứu hộ và có nhân viên cứu hộ giám sát khi chèo SUP.',
      },
      {
        dayNumber: 3,
        title: 'Yoga Đón Nắng Sớm — Thu Hoạch Nông Sản Vườn Hữu Cơ & Kết Thúc Hành Trình',
        summary: 'Thực hành giãn cơ buổi sáng, trải nghiệm nông trại rau sạch và tiễn đoàn về điểm hẹn an toàn.',
        mealsIncluded: 'Sáng, Trưa',
        accommodationInfo: 'Trả lều lúc 11:30',
        safetyNotes: 'Kiểm tra hành lý và hoàn tất phiếu phản hồi sức khỏe sau chuyến đi.',
      },
    ],
    packages: [
      {
        id: 'pkg-dl-std',
        code: 'STANDARD',
        name: 'Gói Tiêu Chuẩn (Glamping 2 khách/lều)',
        description: 'Bao gồm toàn bộ lịch trình, 6 bữa ăn thực dưỡng, bảo hiểm 100.000.000 ₫ và chuyên gia đồng hành.',
        adultPriceVnd: 3200000,
        childPriceVnd: 2200000,
        infantPriceVnd: 0,
        singleSupplementVnd: 900000,
        inclusions: ['Xe đưa đón tại Đà Lạt', '2 đêm Glamping rừng thông', '6 bữa ăn hữu cơ', 'Bảo hiểm du lịch 100 triệu ₫'],
      },
      {
        id: 'pkg-dl-vip',
        code: 'PRIVATE_CABIN',
        name: 'Gói Cabin Gỗ Thông Riêng Tư & Trị Liệu Chuông Xoay',
        description: 'Nâng cấp Cabin gỗ thông khép kín hướng hồ và 1 buổi trị liệu âm thanh chuông xoay 60 phút.',
        adultPriceVnd: 4500000,
        childPriceVnd: 3100000,
        infantPriceVnd: 0,
        singleSupplementVnd: 1400000,
        inclusions: ['Cabin gỗ thông riêng tư', 'Buổi chuông xoay Himalaya 60 phút', 'Xe đưa đón riêng', 'Bảo hiểm 100 triệu ₫'],
      },
    ],
    departures: [
      {
        departureId: 'dep-dl-001',
        startDate: '2026-12-15',
        endDate: '2026-12-17',
        maxCapacity: 16,
        confirmedSeats: 8,
        activeHoldSeats: 2,
        remainingSeats: 6,
        status: 'OPEN',
        bookingCutoffAt: '2026-12-14T10:00:00Z',
        priceModifierVnd: 0,
      },
      {
        departureId: 'dep-dl-002',
        startDate: '2026-12-22',
        endDate: '2026-12-24',
        maxCapacity: 16,
        confirmedSeats: 15,
        activeHoldSeats: 0,
        remainingSeats: 1,
        status: 'OPEN',
        bookingCutoffAt: '2026-12-21T10:00:00Z',
        priceModifierVnd: 300000,
      },
      {
        departureId: 'dep-dl-003',
        startDate: '2026-12-29',
        endDate: '2026-12-31',
        maxCapacity: 16,
        confirmedSeats: 16,
        activeHoldSeats: 0,
        remainingSeats: 0,
        status: 'SOLD_OUT',
        bookingCutoffAt: '2026-12-28T10:00:00Z',
        priceModifierVnd: 500000,
      },
    ],
    inclusions: [
      'Hướng dẫn viên & chuyên gia Shinrin-yoku được cấp chứng chỉ sơ cấp cứu',
      'Bảo hiểm du lịch mức trách nhiệm tối đa 100.000.000 ₫/khách',
      'Lưu trú 2 đêm và thực đơn 6 bữa thực dưỡng địa phương',
      'Thiết bị an toàn, áo phao cứu hộ và bộ sơ cứu y tế tiêu chuẩn',
    ],
    exclusions: ['Vé máy bay/xe khách khứ hồi đến Đà Lạt', 'Chi phí cá nhân ngoài chương trình'],
    cancellationTiers: [
      { minDaysBeforeDeparture: 7, refundPercent: 100 },
      { minDaysBeforeDeparture: 3, refundPercent: 50 },
      { minDaysBeforeDeparture: 0, refundPercent: 0 },
    ],
  },
  {
    id: 'b10c92a4-3210-4f88-901a-44e12c880002',
    code: 'HT-TB-002',
    title: 'Trekking Hoàng Su Phì & Nghỉ Dưỡng Bản Dao Đỏ Thông Nguyên',
    slug: 'trekking-hoang-su-phi-nghi-duong-ban-dao-do',
    subtitle: 'Đi bộ xuyên ruộng bậc thang di sản quốc gia, tắm lá thuốc người Dao Đỏ và thưởng trà Shan Tuyết cổ thụ',
    destination: { name: 'Hà Giang', slug: 'ha-giang', province: 'Hà Giang', region: 'Đông Bắc' },
    primaryActivity: { name: 'Trekking', slug: 'trekking' },
    durationDays: 4,
    durationNights: 3,
    basePriceVnd: 4850000,
    verifiedRatingAvg: 4.8,
    verifiedReviewCount: 19,
    isDemoData: true,
    featured: true,
    partner: {
      id: 'pt-02',
      companyName: 'Northeast Heritage Trails Vietnam JSC',
      travelLicenseNo: '01-0891/2023/TCDL-GP LHQT',
      verificationStatus: 'VERIFIED',
    },
    safetySummary: {
      fitnessLevel: 'MODERATE',
      minAge: 12,
      maxAge: 65,
      requireGuardianConsent: true,
      organizerVerified: true,
    },
    safetyRequirements: {
      fitnessLevel: 'MODERATE',
      minAge: 12,
      maxAge: 65,
      requireGuardianConsent: true,
      swimmingRequired: false,
      insuranceIncluded: true,
      insuranceCoverageVnd: 150000000,
      guideToGuestRatio: '1 HDV bản địa + 1 Porter / 6 khách',
      healthContraindications: 'Yêu cầu thể lực đi bộ 8-12km/ngày trên đường mòn đồi núi độ dốc trung bình.',
      weatherCancellationPolicy: 'Hoàn 100% nếu có cảnh báo mưa lũ hoặc sạt lở đường đèo tại Hà Giang.',
      medicalDisclaimer: 'Hoạt động tắm lá thuốc cổ truyền mang tính thư giãn cơ bắp, không phải dịch vụ khám chữa bệnh.',
    },
    nextOpenDeparture: {
      departureId: 'dep-hg-001',
      startDate: '2026-12-18',
      remainingSeats: 5,
    },
    coverImage: {
      url: '/assets/alpine-bg.jpg',
      altText: 'Thung lũng núi cao Hoàng Su Phì Hà Giang',
      width: 1200,
      height: 800,
    },
    galleryImages: [
      { url: '/assets/alpine-bg.jpg', altText: 'Đỉnh núi mờ sương Hoàng Su Phì' },
      { url: '/assets/hero-bg.jpg', altText: 'Cung đường trekking rừng nguyên sinh' },
    ],
    itineraries: [
      {
        dayNumber: 1,
        title: 'Hà Nội — Hoàng Su Phì — Nhận Bungalow Sinh Thái Thông Nguyên',
        summary: 'Di chuyển bằng xe Limousine tiêu chuẩn an toàn, ngắm cảnh thung lũng Nậm Ty.',
        mealsIncluded: 'Trưa, Tối',
        accommodationInfo: 'Hoàng Su Phì Eco Lodge',
        safetyNotes: 'Thắt dây an toàn suốt hành trình đèo dốc.',
      },
      {
        dayNumber: 2,
        title: 'Trekking Rừng Trà Shan Tuyết 300 Năm Tuổi & Tắm Lá Thuốc Dao Đỏ',
        summary: 'Hành trình 10km qua rừng trà cổ thụ, tìm hiểu quy trình sao trà thủ công và ngâm bồn gỗ Pơ-mu lá thuốc.',
        mealsIncluded: 'Sáng, Trưa, Tối',
        accommodationInfo: 'Homestay Bản Dao Đỏ Nậm Hồng',
        safetyNotes: 'Sử dụng gậy trekking và giày chống trượt.',
      },
    ],
    packages: [
      {
        id: 'pkg-hg-std',
        code: 'STANDARD',
        name: 'Gói Trekking Bản Địa Tiêu Chuẩn',
        description: 'Trọn gói xe đưa đón, porter hỗ trợ hành lý, ăn uống và tắm lá thuốc Dao Đỏ.',
        adultPriceVnd: 4850000,
        childPriceVnd: 3600000,
        infantPriceVnd: 0,
        singleSupplementVnd: 1200000,
        inclusions: ['Xe Limousine khứ hồi', 'Porter bản địa', 'Bảo hiểm 150 triệu ₫', 'Tắm lá thuốc Dao Đỏ'],
      },
    ],
    departures: [
      {
        departureId: 'dep-hg-001',
        startDate: '2026-12-18',
        endDate: '2026-12-21',
        maxCapacity: 12,
        confirmedSeats: 7,
        activeHoldSeats: 0,
        remainingSeats: 5,
        status: 'OPEN',
        bookingCutoffAt: '2026-12-16T12:00:00Z',
        priceModifierVnd: 0,
      },
    ],
    inclusions: ['Xe đưa đón khứ hồi', 'HDV bản địa & Porter', 'Bảo hiểm 150.000.000 ₫'],
    exclusions: ['Đồ uống có cồn', 'Chi phí cá nhân'],
    cancellationTiers: [
      { minDaysBeforeDeparture: 7, refundPercent: 100 },
      { minDaysBeforeDeparture: 3, refundPercent: 50 },
      { minDaysBeforeDeparture: 0, refundPercent: 0 },
    ],
  },
  {
    id: 'b10c92a4-3210-4f88-901a-44e12c880003',
    code: 'HT-SP-003',
    title: 'Slow Travel Thung Lũng Mường Hoa & Nghỉ Dưỡng Thảo Dược Sa Pa',
    slug: 'slow-travel-thung-lung-muong-hoa-nghi-duong-thao-duoc-sa-pa',
    subtitle: 'Đi bộ nhẹ nhàng qua bản Tả Van, học nhuộm chàm thủ công với nghệ nhân H’Mông và thiền trà bên suối',
    destination: { name: 'Sa Pa', slug: 'sa-pa', province: 'Lào Cai', region: 'Tây Bắc' },
    primaryActivity: { name: 'Wellness Retreat', slug: 'wellness-retreat' },
    durationDays: 2,
    durationNights: 1,
    basePriceVnd: 2650000,
    verifiedRatingAvg: 4.9,
    verifiedReviewCount: 34,
    isDemoData: true,
    featured: true,
    partner: {
      id: 'pt-01',
      companyName: 'Dalat Forest Healing & Eco Retreats Co., Ltd',
      travelLicenseNo: '79-0412/2024/TCDL-GP LHQT',
      verificationStatus: 'VERIFIED',
    },
    safetySummary: {
      fitnessLevel: 'EASY',
      minAge: 5,
      maxAge: 75,
      requireGuardianConsent: true,
      organizerVerified: true,
    },
    safetyRequirements: {
      fitnessLevel: 'EASY',
      minAge: 5,
      maxAge: 75,
      requireGuardianConsent: true,
      swimmingRequired: false,
      insuranceIncluded: true,
      insuranceCoverageVnd: 100000000,
      guideToGuestRatio: '1 HDV / 10 khách',
      healthContraindications: 'Phù hợp cho cả gia đình có trẻ em từ 5 tuổi và người lớn tuổi có sức khỏe ổn định.',
      weatherCancellationPolicy: 'Đổi lịch hoặc hoàn tiền 100% khi có sương mù dày đặc hoặc mưa lũ không đảm bảo an toàn.',
      medicalDisclaimer: 'Trải nghiệm ngâm chân thảo dược giúp lưu thông khí huyết nhẹ nhàng, không thay thế điều trị y tế.',
    },
    nextOpenDeparture: {
      departureId: 'dep-sp-001',
      startDate: '2026-12-20',
      remainingSeats: 9,
    },
    coverImage: {
      url: '/assets/card-thumb.jpg',
      altText: 'Hồ nước và thung lũng xanh ngọc bích tại Sa Pa',
      width: 1200,
      height: 800,
    },
    galleryImages: [{ url: '/assets/card-thumb.jpg', altText: 'Thung lũng Mường Hoa Sa Pa' }],
    itineraries: [
      {
        dayNumber: 1,
        title: 'Đi Bộ Thung Lũng Mường Hoa — Xưởng Nhuộm Chàm Bản Tả Van',
        summary: 'Khám phá đời sống văn hóa bản địa và thưởng thức bữa trưa thực dưỡng bên suối Mường Hoa.',
        mealsIncluded: 'Trưa, Tối',
        accommodationInfo: 'Mường Hoa Riverside Retreat',
        safetyNotes: 'Đường lát đá dễ đi, luôn đi theo đoàn.',
      },
    ],
    packages: [
      {
        id: 'pkg-sp-std',
        code: 'STANDARD',
        name: 'Gói Nghỉ Dưỡng Cuối Tuần 2N1Đ',
        description: 'Bao gồm Bungalow ven suối, workshop nhuộm chàm và ngâm chân thảo dược.',
        adultPriceVnd: 2650000,
        childPriceVnd: 1850000,
        infantPriceVnd: 0,
        singleSupplementVnd: 750000,
        inclusions: ['1 đêm Bungalow ven suối', 'Workshop nhuộm chàm', 'Bảo hiểm 100 triệu ₫'],
      },
    ],
    departures: [
      {
        departureId: 'dep-sp-001',
        startDate: '2026-12-20',
        endDate: '2026-12-21',
        maxCapacity: 15,
        confirmedSeats: 6,
        activeHoldSeats: 0,
        remainingSeats: 9,
        status: 'OPEN',
        bookingCutoffAt: '2026-12-19T12:00:00Z',
        priceModifierVnd: 0,
      },
    ],
    inclusions: ['Lưu trú Bungalow ven suối', 'Bảo hiểm 100.000.000 ₫'],
    exclusions: ['Chi phí cá nhân'],
    cancellationTiers: [
      { minDaysBeforeDeparture: 7, refundPercent: 100 },
      { minDaysBeforeDeparture: 3, refundPercent: 50 },
      { minDaysBeforeDeparture: 0, refundPercent: 0 },
    ],
  },
];

export const DEMO_DESTINATIONS: DestinationItem[] = [
  {
    id: 'dest-da-lat',
    name: 'Đà Lạt & Cao Nguyên Lâm Viên',
    slug: 'da-lat',
    province: 'Lâm Đồng',
    region: 'Tây Nguyên',
    shortDescription: 'Rừng thông ba lá cổ thụ, hồ Tuyền Lâm tĩnh lặng và đồi chè Cầu Đất ngập nắng sớm — thủ phủ du lịch chữa lành Việt Nam.',
    bestSeason: 'Tháng 11 – Tháng 4 (Mùa săn mây & mai anh đào)',
    altitudeMeters: 1500,
    activeTourCount: 12,
    coverImageUrl: '/assets/tea-hills-bg.jpg',
    isSafetyVerified: true,
    isDemoData: true,
    hotspots: [
      {
        id: 'poi-cau-dat',
        name: 'Đồi Chè Cổ Cầu Đất (Điểm săn mây bình minh)',
        lat: 11.8832,
        lng: 108.5621,
        elevation: '1.650m',
        safetyNote: 'Đã xác minh đường bộ an toàn, có trạm dừng chân và sóng 4G ổn định.',
        isSafetyVerifiedPoi: true,
      },
      {
        id: 'poi-tuyen-lam',
        name: 'Khu Rừng Thông & Bến Thuyền Hồ Tuyền Lâm',
        lat: 11.8935,
        lng: 108.4312,
        elevation: '1.420m',
        safetyNote: 'Khu vực mặt nước được quản lý, bắt buộc mặc áo phao khi chèo SUP.',
        isSafetyVerifiedPoi: true,
      },
    ],
  },
  {
    id: 'dest-ha-giang',
    name: 'Hoàng Su Phì — Hà Giang',
    slug: 'ha-giang',
    province: 'Hà Giang',
    region: 'Đông Bắc',
    shortDescription: 'Di sản ruộng bậc thang kỳ vĩ, rừng trà Shan Tuyết cổ thụ trên đỉnh Tây Côn Lĩnh và văn hóa bản địa Dao Đỏ.',
    bestSeason: 'Tháng 9 – Tháng 11 (Mùa lúa chín vàng & săn mây)',
    altitudeMeters: 1800,
    activeTourCount: 8,
    coverImageUrl: '/assets/alpine-bg.jpg',
    isSafetyVerified: true,
    isDemoData: true,
    hotspots: [
      {
        id: 'poi-thong-nguyen',
        name: 'Thung Lũng Thông Nguyên & Bản Nậm Hồng',
        lat: 22.6124,
        lng: 104.6911,
        elevation: '1.350m',
        safetyNote: 'Có trạm y tế xã và đội dẫn đường bản địa được đào tạo sơ cứu.',
        isSafetyVerifiedPoi: true,
      },
    ],
  },
  {
    id: 'dest-sa-pa',
    name: 'Thung Lũng Mường Hoa — Sa Pa',
    slug: 'sa-pa',
    province: 'Lào Cai',
    region: 'Tây Bắc',
    shortDescription: 'Suối Mường Hoa róc rách qua bản Tả Van, rừng thảo quả dưới chân Hoàng Liên Sơn và liệu pháp tắm lá thuốc người Dao.',
    bestSeason: 'Tháng 3 – Tháng 5 & Tháng 9 – Tháng 11',
    altitudeMeters: 1600,
    activeTourCount: 10,
    coverImageUrl: '/assets/card-thumb.jpg',
    isSafetyVerified: true,
    isDemoData: true,
    hotspots: [
      {
        id: 'poi-ta-van',
        name: 'Cung Đường Đi Bộ Bản Tả Van – Giàng Tả Chải',
        lat: 22.2971,
        lng: 103.8964,
        elevation: '1.280m',
        safetyNote: 'Tuyến đi bộ cấp độ Dễ (Easy), phù hợp gia đình và người mới bắt đầu.',
        isSafetyVerifiedPoi: true,
      },
    ],
  },
];

export const DEMO_ACTIVITIES: ActivityCategoryItem[] = [
  {
    id: 'act-01',
    name: 'Healing Tourism (Du lịch chữa lành)',
    slug: 'healing-tourism',
    tagline: 'Thiền rừng Shinrin-yoku, hít thở chánh niệm và phục hồi năng lượng tự nhiên',
    description: 'Các hành trình thiết kế chậm rãi dưới tán rừng thông và suối nguồn trong lành, tập trung vào giấc ngủ sâu, ẩm thực thực dưỡng và cân bằng tinh thần.',
    fitnessRecommendation: 'EASY',
    equipmentChecklist: ['Giày đi bộ êm chân', 'Áo khoác giữ nhiệt nhẹ', 'Bình nước cá nhân'],
    safetyStandard: 'Tỷ lệ 1 chuyên gia đồng hành / 8 khách; 100% điểm lưu trú có phương án y tế dự phòng.',
    activeTourCount: 14,
    coverImageUrl: '/assets/tea-hills-bg.jpg',
  },
  {
    id: 'act-02',
    name: 'Trekking & Hiking Có Kiểm Soát',
    slug: 'trekking',
    tagline: 'Chinh phục những cung đường mòn rừng nguyên sinh và ruộng bậc thang cùng HDV bản địa',
    description: 'Mỗi cung đường đều được khảo sát định kỳ, trang bị thiết bị định vị GPS, bộ đàm liên lạc và đội ngũ Porter giàu kinh nghiệm.',
    fitnessRecommendation: 'MODERATE',
    equipmentChecklist: ['Giày trekking cổ lửng chống trượt', 'Gậy leo núi', 'Áo mưa bộ nhẹ', 'Đèn pin đội đầu'],
    safetyStandard: 'Không tự ý tách đoàn; tự động tạm dừng & hoàn 100% khi có cảnh báo thời tiết xấu.',
    activeTourCount: 9,
    coverImageUrl: '/assets/alpine-bg.jpg',
  },
  {
    id: 'act-03',
    name: 'Glamping & Cắm Trại Sinh Thái',
    slug: 'glamping',
    tagline: 'Ngủ dưới bầu trời sao cao nguyên trong khu lều tiện nghi, ấm áp và an toàn',
    description: 'Khu cắm trại được quy hoạch hợp pháp, cách xa vùng có nguy cơ lũ quét, trang bị đầy đủ hệ thống sưởi, vệ sinh khép kín và bảo vệ trực đêm.',
    fitnessRecommendation: 'EASY',
    equipmentChecklist: ['Quần áo ấm ban đêm', 'Kem chống côn trùng thảo mộc'],
    safetyStandard: 'Bãi trại có hàng rào bảo vệ, bình chữa cháy tại chỗ và nhân viên trực 24/7.',
    activeTourCount: 7,
    coverImageUrl: '/assets/hero-bg.jpg',
  },
  {
    id: 'act-04',
    name: 'Wellness Retreat & Thảo Dược Bản Địa',
    slug: 'wellness-retreat',
    tagline: 'Yoga bình minh, tắm lá thuốc cổ truyền người Dao và ẩm thực hữu cơ theo mùa',
    description: 'Kết hợp trí tuệ thảo dược bản địa Việt Nam với không gian nghỉ dưỡng sinh thái tĩnh lặng.',
    fitnessRecommendation: 'EASY',
    equipmentChecklist: ['Trang phục tập Yoga co giãn', 'Tất giữ ấm'],
    safetyStandard: 'Không tuyên bố chữa bệnh y khoa; sàng lọc dị ứng thảo dược trước khi trải nghiệm.',
    activeTourCount: 11,
    coverImageUrl: '/assets/card-thumb.jpg',
  },
];

export const DEMO_BLOG_POSTS: BlogPostItem[] = [
  {
    id: 'post-01',
    title: 'Nghệ Thuật Tắm Rừng (Shinrin-yoku) Tại Đà Lạt: Hướng Dẫn An Toàn Cho Người Mới',
    slug: 'nghe-thuat-tam-rung-shinrin-yoku-tai-da-lat',
    category: 'Cẩm Nang Chữa Lành',
    excerpt: 'Khám phá cách đi bộ chậm dưới tán thông ba lá, kích hoạt 5 giác quan và những nguyên tắc an toàn bắt buộc khi vào rừng.',
    contentParagraphs: [
      'Shinrin-yoku (Tắm rừng) không phải là một buổi đi bộ đường dài vội vã, mà là nghệ thuật hiện diện trọn vẹn với thiên nhiên qua hơi thở, âm thanh gió thổi qua tán thông và hương nhựa gỗ tự nhiên.',
      'Tại cao nguyên Lâm Viên (Đà Lạt), độ cao 1.500m cùng rừng thông ba lá tạo nên bầu không khí giàu phytoncide tự nhiên. Tuy nhiên, du khách luôn cần đi theo tuyến đường mòn đã được thẩm định an toàn và có hướng dẫn viên đồng hành.',
      'Lưu ý quan trọng: Các chương trình du lịch chữa lành giúp thư giãn tinh thần và giảm căng thẳng thường nhật, hoàn toàn không thay thế cho việc khám hay điều trị y khoa chuyên nghiệp.',
    ],
    authorName: 'ThS. Lê Minh Thảo — Chuyên gia Du lịch Bền vững',
    publishedAt: '2026-11-20',
    readingMinutes: 6,
    coverImageUrl: '/assets/tea-hills-bg.jpg',
    relatedTourSlugs: ['hanh-trinh-chua-lanh-rung-thong-san-may-cau-dat'],
    isDemoData: true,
  },
  {
    id: 'post-02',
    title: 'Checklist Chuẩn Bị Thể Lực & Trang Bị Khi Trekking Hoàng Su Phì Mùa Săn Mây',
    slug: 'checklist-chuan-bi-the-luc-va-trang-bi-trekking-hoang-su-phi',
    category: 'Kinh Nghiệm Trekking An Toàn',
    excerpt: 'Từ việc chọn giày chống trượt, áo giữ nhiệt 3 lớp đến quy định người giám hộ cho khách dưới 18 tuổi trên các cung đường Đông Bắc.',
    contentParagraphs: [
      'Hoàng Su Phì (Hà Giang) sở hữu những thung lũng ruộng bậc thang và rừng trà Shan Tuyết cổ thụ ở độ cao từ 1.200m đến 1.800m. Để tận hưởng trọn vẹn vẻ đẹp này, chuẩn bị trang bị đúng chuẩn là yếu tố quyết định.',
      'Mọi hành khách tham gia cần khai báo trung thực tình trạng sức khỏe, tuân thủ tỷ lệ hướng dẫn viên và kiểm tra dự báo thời tiết 48 giờ trước giờ khởi hành.',
    ],
    authorName: 'Trần Quốc Khánh — Đội trưởng An toàn Đường mòn',
    publishedAt: '2026-11-15',
    readingMinutes: 8,
    coverImageUrl: '/assets/alpine-bg.jpg',
    relatedTourSlugs: ['trekking-hoang-su-phi-nghi-duong-ban-dao-do'],
    isDemoData: true,
  },
];

export interface TourFilterParams {
  q?: string;
  destination?: string;
  activity?: string;
  fitnessLevel?: string;
  minPriceVnd?: number;
  maxPriceVnd?: number;
  durationDays?: number;
  minSeats?: number;
  childFriendly?: boolean;
  sort?: 'popular' | 'price_asc' | 'price_desc' | 'rating_desc' | 'departure_asc' | 'newest';
}

export async function fetchToursCatalog(filters: TourFilterParams = {}): Promise<{
  data: TourItem[];
  isDemoFallback: boolean;
}> {
  try {
    const query = new URLSearchParams();
    if (filters.q) query.set('q', filters.q);
    if (filters.destination) query.set('destination', filters.destination);
    if (filters.activity) query.set('activity', filters.activity);
    if (filters.fitnessLevel) query.set('fitnessLevel', filters.fitnessLevel);
    if (filters.minPriceVnd) query.set('minPriceVnd', String(filters.minPriceVnd));
    if (filters.maxPriceVnd) query.set('maxPriceVnd', String(filters.maxPriceVnd));
    if (filters.sort) query.set('sort', filters.sort);
    const qs = query.toString();
    const res = await apiRequest<{ data: TourItem[] }>(`/tours${qs ? `?${qs}` : ''}`);
    if (Array.isArray(res.data) && res.data.length > 0) {
      return { data: res.data, isDemoFallback: false };
    }
  } catch {
    // Fallback to labeled demo catalog when backend API is offline
  }

  let items = [...DEMO_TOURS];
  if (filters.q) {
    const keyword = filters.q.trim().toLowerCase();
    items = items.filter(
      (t) =>
        t.title.toLowerCase().includes(keyword) ||
        t.destination.name.toLowerCase().includes(keyword) ||
        t.code.toLowerCase().includes(keyword) ||
        t.subtitle.toLowerCase().includes(keyword)
    );
  }
  if (filters.destination) {
    items = items.filter((t) => t.destination.slug === filters.destination);
  }
  if (filters.activity) {
    items = items.filter((t) => t.primaryActivity.slug === filters.activity);
  }
  if (filters.fitnessLevel) {
    items = items.filter((t) => t.safetySummary.fitnessLevel === filters.fitnessLevel);
  }
  if (typeof filters.minPriceVnd === 'number' && filters.minPriceVnd > 0) {
    items = items.filter((t) => t.basePriceVnd >= filters.minPriceVnd!);
  }
  if (typeof filters.maxPriceVnd === 'number' && filters.maxPriceVnd > 0) {
    items = items.filter((t) => t.basePriceVnd <= filters.maxPriceVnd!);
  }
  if (typeof filters.durationDays === 'number' && filters.durationDays > 0) {
    items = items.filter((t) => t.durationDays === filters.durationDays);
  }
  if (typeof filters.minSeats === 'number' && filters.minSeats > 0) {
    items = items.filter((t) => t.nextOpenDeparture.remainingSeats >= filters.minSeats!);
  }
  if (filters.childFriendly) {
    items = items.filter((t) => t.safetySummary.minAge < 12);
  }

  const sortKey = filters.sort || 'popular';
  items.sort((a, b) => {
    switch (sortKey) {
      case 'price_asc':
        return a.basePriceVnd - b.basePriceVnd;
      case 'price_desc':
        return b.basePriceVnd - a.basePriceVnd;
      case 'rating_desc':
        return b.verifiedRatingAvg - a.verifiedRatingAvg;
      case 'departure_asc':
        return a.nextOpenDeparture.startDate.localeCompare(b.nextOpenDeparture.startDate);
      case 'newest':
        return b.code.localeCompare(a.code);
      case 'popular':
      default:
        return b.verifiedReviewCount - a.verifiedReviewCount;
    }
  });

  return { data: items, isDemoFallback: true };
}

export async function requestServerQuote(payload: ServerQuoteRequest): Promise<ServerQuoteResponse> {
  try {
    const res = await apiRequest<{ data: ServerQuoteResponse }>('/bookings/quote', {
      method: 'POST',
      body: payload,
    });
    return { ...res.data, isDemoFallback: false };
  } catch {
    // Graceful labeled demo quote calculation in integer VND matching backend rules
    const tour =
      DEMO_TOURS.find((t) => t.departures.some((d) => d.departureId === payload.departureId)) || DEMO_TOURS[0];
    const pkg = tour.packages.find((p) => p.id === payload.packageId) || tour.packages[0];
    const dep = tour.departures.find((d) => d.departureId === payload.departureId) || tour.departures[0];

    const adultCount = payload.guests.filter((g) => g.guestType === 'ADULT').length || 1;
    const childCount = payload.guests.filter((g) => g.guestType === 'CHILD').length;
    const infantCount = payload.guests.filter((g) => g.guestType === 'INFANT').length;
    const singleRooms = payload.guests.filter((g) => g.singleRoomRequested).length;

    const adultUnitPriceVnd = pkg.adultPriceVnd + dep.priceModifierVnd;
    const childUnitPriceVnd = pkg.childPriceVnd;
    const singleSupplementTotalVnd = singleRooms * pkg.singleSupplementVnd;
    const subtotalAmountVnd =
      adultCount * adultUnitPriceVnd + childCount * childUnitPriceVnd + singleSupplementTotalVnd;

    const normalizedCoupon = (payload.couponCode || '').trim().toUpperCase();
    let discountAmountVnd = 0;
    if (normalizedCoupon === 'HEALING200K') {
      discountAmountVnd = 200000;
    } else if (normalizedCoupon === 'FOREST10') {
      discountAmountVnd = Math.min(500000, Math.round(subtotalAmountVnd * 0.1));
    }

    const totalAmountVnd = Math.max(0, subtotalAmountVnd - discountAmountVnd);
    const dueNowAmountVnd =
      payload.paymentPlan === 'DEPOSIT_50' ? Math.round(totalAmountVnd * 0.5) : totalAmountVnd;

    return {
      currency: 'VND',
      departureId: dep.departureId,
      packageId: pkg.id,
      remainingSeatsSnapshot: dep.remainingSeats,
      isDemoFallback: true,
      eligibility: {
        isEligible: dep.remainingSeats >= adultCount + childCount,
        requiresGuardianConsent: childCount > 0,
        minAge: tour.safetyRequirements.minAge,
        maxAge: tour.safetyRequirements.maxAge,
      },
      pricingBreakdown: {
        adultCount,
        adultUnitPriceVnd,
        childCount,
        childUnitPriceVnd,
        infantCount,
        infantUnitPriceVnd: 0,
        singleSupplementTotalVnd,
        subtotalAmountVnd,
        discountAmountVnd,
        totalAmountVnd,
        dueNowAmountVnd,
        appliedCouponCode: discountAmountVnd > 0 ? normalizedCoupon : undefined,
      },
    };
  }
}
