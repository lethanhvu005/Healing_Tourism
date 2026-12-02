import { ApiError } from '../../services/api/authBookingApi';

export async function operationsRead<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1/operations/${path}`, { credentials: 'include', signal });
  const data = await response.json();
  if (!response.ok) throw new ApiError(data.detail || 'Không thể tải dữ liệu vận hành.', response.status, data.code);
  return data as T;
}

export interface PageData<T> { data: T[]; meta: { page: number; totalItems: number; totalPages: number } }
export interface OrderRow { id: string; bookingCode: string; status: string; tourTitle: string; guestCount: number; finalAmountVnd: number; createdAt: string }
export interface CustomerRow { id: string; name: string; email: string; active: boolean; deleted: boolean; createdAt: string }
export interface AuditRow { id: string; actorId: string; action: string; targetType: string; targetId: string; correlationId: string; createdAt: string; changes: Record<string, unknown> }
export interface Dashboard {
  start: string; end: string; orderCount: number; confirmedOrderValueVnd: number; receivedVnd: number; refundedVnd: number;
  netReceivedVnd: number; pendingRefundVnd: number; reconciliationVnd: number; cancellationRate: number;
  customerCount: number; tourCount: number; partnerCount: number;
  bestsellers: Array<{ tourId: string; title: string; orders: number; guests: number }>;
}
