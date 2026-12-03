import { ApiError } from '../../services/api/authBookingApi';

export async function partnerRead<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1/partner/${path}`, { credentials: 'include', signal });
  const data = await response.json();
  if (!response.ok) throw new ApiError(data.detail || 'Không thể tải dữ liệu đối tác.', response.status, data.code);
  return data as T;
}

export interface PartnerProfile {
  id: string;
  companyName: string;
  taxCode: string;
  travelLicenseNo: string;
  verificationStatus: string;
  commissionRateBps: number;
}

export interface PartnerSummary {
  verificationStatus: string;
  commissionRateBps: number;
  tourCount: number;
  publishedTourCount: number;
  bookingCount: number;
  grossReceivedVnd: number;
  refundedVnd: number;
  commissionAmountVnd: number;
  netPayableVnd: number;
  pendingSettlementCount: number;
}

export interface PartnerDeparture {
  id: string;
  tourId: string;
  tourTitle: string;
  startDate: string;
  endDate: string;
  maxCapacity: number;
  confirmedSeats: number;
  activeHoldSeats: number;
  remainingSeats: number;
  priceModifierVnd: number;
  status: string;
}

export interface PartnerReview {
  id: string;
  tourId: string;
  tourTitle: string;
  authorName: string;
  rating: number;
  comment: string;
  partnerReply: string;
  status: string;
  createdAt: string;
}

export interface PartnerSettlement {
  id: string;
  partner: string;
  period_start: string;
  period_end: string;
  grossAmountVnd: number;
  refundAmountVnd: number;
  commissionAmountVnd: number;
  netAmountVnd: number;
  status: string;
  created_at: string;
}
