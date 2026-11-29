import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import {
  BookingRecord,
  CreateHoldPayload,
  DEMO_TOURS,
  generateIdempotencyKey,
  UserRole,
} from '../lib/api';

export interface ToastMessage {
  id: string;
  message: string;
  tone: 'info' | 'success' | 'warning' | 'danger';
}

export interface UserSession {
  id: string;
  fullName: string;
  email: string;
  phone: string;
  role: UserRole;
  mfaVerified: boolean;
  partnerId?: string;
  partnerCompanyName?: string;
  marketingConsentAccepted: boolean;
}

interface AppContextValue {
  user: UserSession;
  switchRole: (role: UserRole) => void;
  login: (email: string, role?: UserRole, fullName?: string) => void;
  logout: () => void;
  updateProfile: (patch: Partial<UserSession>) => void;
  favoriteSlugs: string[];
  toggleFavorite: (slug: string) => void;
  bookings: BookingRecord[];
  activeBookingId: string | null;
  createHoldBooking: (payload: CreateHoldPayload) => BookingRecord;
  cancelCustomerBooking: (bookingId: string, reason: string) => BookingRecord | null;
  toasts: ToastMessage[];
  showToast: (message: string, tone?: ToastMessage['tone']) => void;
  dismissToast: (id: string) => void;
}

const DEFAULT_BOOKINGS: BookingRecord[] = [
  {
    bookingId: 'bk-demo-1001',
    bookingCode: 'HT-20261129-8F3K9A',
    holdId: 'hold-demo-1001',
    tourSlug: 'hanh-trinh-chua-lanh-rung-thong-san-may-cau-dat',
    tourTitle: 'Hành Trình Chữa Lành Rừng Thông & Săn Mây Cầu Đất',
    destinationName: 'Đà Lạt, Lâm Đồng',
    partnerName: 'Dalat Forest Healing & Eco Retreats Co., Ltd',
    partnerLicenseNo: '79-0412/2024/TCDL-GP LHQT',
    startDate: '2026-12-15',
    endDate: '2026-12-17',
    packageName: 'Gói Tiêu Chuẩn (Glamping 2 khách/lều)',
    status: 'CONFIRMED',
    paymentStatus: 'PAID',
    refundStatus: 'NONE',
    holdStatus: 'CONVERTED',
    holdExpiresAt: new Date(Date.now() + 15 * 60 * 1000).toISOString(),
    seatCount: 2,
    currency: 'VND',
    subtotalAmountVnd: 5400000,
    discountAmountVnd: 200000,
    totalAmountVnd: 5200000,
    dueNowAmountVnd: 5200000,
    paidAmountVnd: 5200000,
    refundedAmountVnd: 0,
    qrVerificationToken: 'HT-QR-VERIFIED-8F3K9A-2026',
    isDemoData: true,
    contact: {
      fullName: 'Nguyễn Minh An',
      email: 'minhan@healingtourism.vn',
      phone: '0901234567',
    },
    priceSnapshot: {
      capturedAtUtc: '2026-11-29T08:30:00Z',
      packageCode: 'STANDARD',
      adultUnitPriceVnd: 3200000,
      childUnitPriceVnd: 2200000,
      couponCode: 'HEALING200K',
      discountAmountVnd: 200000,
    },
    policySnapshot: {
      capturedAtUtc: '2026-11-29T08:30:00Z',
      minAge: 6,
      maxAge: 70,
      fitnessLevel: 'EASY',
      cancellationTiers: [
        { minDaysBeforeDeparture: 7, refundPercent: 100 },
        { minDaysBeforeDeparture: 3, refundPercent: 50 },
        { minDaysBeforeDeparture: 0, refundPercent: 0 },
      ],
      weatherForceMajeureRefundPercent: 100,
    },
    statusHistory: [
      {
        status: 'PENDING_PAYMENT',
        timestampUtc: '2026-11-29T08:30:00Z',
        note: 'Khởi tạo lệnh giữ chỗ nguyên tử (TTL 15 phút).',
      },
      {
        status: 'CONFIRMED',
        timestampUtc: '2026-11-29T08:33:15Z',
        note: 'Hệ thống xác minh chữ ký HMAC-SHA256 từ cổng thanh toán thành công.',
      },
    ],
  },
  {
    bookingId: 'bk-demo-1002',
    bookingCode: 'HT-20261129-EX9902',
    holdId: 'hold-demo-1002',
    tourSlug: 'trekking-hoang-su-phi-nghi-duong-ban-dao-do',
    tourTitle: 'Trekking Hoàng Su Phì & Nghỉ Dưỡng Bản Dao Đỏ Thông Nguyên',
    destinationName: 'Hà Giang',
    partnerName: 'Northeast Heritage Trails Vietnam JSC',
    partnerLicenseNo: '01-0891/2023/TCDL-GP LHQT',
    startDate: '2026-12-18',
    endDate: '2026-12-21',
    packageName: 'Gói Trekking Bản Địa Tiêu Chuẩn',
    status: 'EXCEPTION_RECONCILE',
    paymentStatus: 'LATE_RECONCILE',
    refundStatus: 'NONE',
    holdStatus: 'EXPIRED',
    holdExpiresAt: '2026-11-29T07:15:00Z',
    seatCount: 1,
    currency: 'VND',
    subtotalAmountVnd: 4850000,
    discountAmountVnd: 0,
    totalAmountVnd: 4850000,
    dueNowAmountVnd: 4850000,
    paidAmountVnd: 4850000,
    refundedAmountVnd: 0,
    isDemoData: true,
    contact: {
      fullName: 'Trần Hoàng Nam',
      email: 'hoangnam@example.com',
      phone: '0912345678',
    },
    priceSnapshot: {
      capturedAtUtc: '2026-11-29T07:00:00Z',
      packageCode: 'STANDARD',
      adultUnitPriceVnd: 4850000,
      childUnitPriceVnd: 3600000,
      discountAmountVnd: 0,
    },
    policySnapshot: {
      capturedAtUtc: '2026-11-29T07:00:00Z',
      minAge: 12,
      maxAge: 65,
      fitnessLevel: 'MODERATE',
      cancellationTiers: [
        { minDaysBeforeDeparture: 7, refundPercent: 100 },
        { minDaysBeforeDeparture: 3, refundPercent: 50 },
        { minDaysBeforeDeparture: 0, refundPercent: 0 },
      ],
      weatherForceMajeureRefundPercent: 100,
    },
    statusHistory: [
      {
        status: 'PENDING_PAYMENT',
        timestampUtc: '2026-11-29T07:00:00Z',
        note: 'Giữ chỗ nguyên tử TTL 15 phút.',
      },
      {
        status: 'EXCEPTION_RECONCILE',
        timestampUtc: '2026-11-29T07:21:00Z',
        note: 'Webhook thanh toán đến muộn sau khi hết hạn giữ chỗ — Chờ bộ phận đối soát xử lý (Không tự cấp chỗ vượt capacity).',
      },
    ],
  },
];

const AppContext = createContext<AppContextValue | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode; initialRole?: UserRole }> = ({
  children,
  initialRole = 'CUSTOMER',
}) => {
  const [user, setUser] = useState<UserSession>({
    id: 'usr-customer-01',
    fullName: 'Nguyễn Minh An',
    email: 'minhan@healingtourism.vn',
    phone: '0901234567',
    role: initialRole,
    mfaVerified: true,
    partnerId: 'pt-01',
    partnerCompanyName: 'Dalat Forest Healing & Eco Retreats Co., Ltd',
    marketingConsentAccepted: false,
  });

  const [favoriteSlugs, setFavoriteSlugs] = useState<string[]>([
    'hanh-trinh-chua-lanh-rung-thong-san-may-cau-dat',
  ]);
  const [bookings, setBookings] = useState<BookingRecord[]>(DEFAULT_BOOKINGS);
  const [activeBookingId, setActiveBookingId] = useState<string | null>(DEFAULT_BOOKINGS[0].bookingId);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const showToast = useCallback((message: string, tone: ToastMessage['tone'] = 'info') => {
    const id = generateIdempotencyKey();
    setToasts((prev) => [...prev.slice(-3), { id, message, tone }]);
  }, []);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const switchRole = useCallback(
    (role: UserRole) => {
      setUser((prev) => ({
        ...prev,
        role,
        mfaVerified: true,
      }));
      showToast(`Đã chuyển vai trò kiểm thử sang: ${role}`, 'info');
    },
    [showToast]
  );

  const login = useCallback(
    (email: string, role: UserRole = 'CUSTOMER', fullName = 'Nguyễn Minh An') => {
      setUser((prev) => ({
        ...prev,
        email,
        fullName,
        role,
        mfaVerified: true,
      }));
      showToast(`Đăng nhập thành công với tài khoản ${email}`, 'success');
    },
    [showToast]
  );

  const logout = useCallback(() => {
    setUser((prev) => ({
      ...prev,
      role: 'GUEST',
      mfaVerified: false,
    }));
    showToast('Đã đăng xuất và thu hồi phiên làm việc.', 'info');
  }, [showToast]);

  const updateProfile = useCallback(
    (patch: Partial<UserSession>) => {
      setUser((prev) => ({ ...prev, ...patch }));
      showToast('Đã lưu cập nhật hồ sơ cá nhân & tùy chọn quyền riêng tư.', 'success');
    },
    [showToast]
  );

  const toggleFavorite = useCallback(
    (slug: string) => {
      setFavoriteSlugs((prev) => {
        const exists = prev.includes(slug);
        const next = exists ? prev.filter((item) => item !== slug) : [...prev, slug];
        showToast(
          exists ? 'Đã xóa tour khỏi danh sách yêu thích.' : 'Đã lưu tour vào danh sách yêu thích.',
          'info'
        );
        return next;
      });
    },
    [showToast]
  );

  const createHoldBooking = useCallback(
    (payload: CreateHoldPayload): BookingRecord => {
      const tour = DEMO_TOURS.find((t) => t.slug === payload.tourSlug) || DEMO_TOURS[0];
      const pkg = tour.packages.find((p) => p.id === payload.packageId) || tour.packages[0];
      const dep =
        tour.departures.find((d) => d.departureId === payload.departureId) || tour.departures[0];

      const adultCount = payload.guests.filter((g) => g.guestType === 'ADULT').length || 1;
      const childCount = payload.guests.filter((g) => g.guestType === 'CHILD').length;
      const singleCount = payload.guests.filter((g) => g.singleRoomRequested).length;

      const adultUnitPriceVnd = pkg.adultPriceVnd + dep.priceModifierVnd;
      const childUnitPriceVnd = pkg.childPriceVnd;
      const subtotalAmountVnd =
        adultCount * adultUnitPriceVnd +
        childCount * childUnitPriceVnd +
        singleCount * pkg.singleSupplementVnd;
      const discountAmountVnd =
        (payload.couponCode || '').trim().toUpperCase() === 'HEALING200K' ? 200000 : 0;
      const totalAmountVnd = Math.max(0, subtotalAmountVnd - discountAmountVnd);
      const dueNowAmountVnd =
        payload.paymentPlan === 'DEPOSIT_50' ? Math.round(totalAmountVnd * 0.5) : totalAmountVnd;

      const nowIso = new Date().toISOString();
      const expiresIso = new Date(Date.now() + 15 * 60 * 1000).toISOString();
      const codeSuffix = Math.random().toString(36).substring(2, 8).toUpperCase();

      const newRecord: BookingRecord = {
        bookingId: `bk-${Date.now()}`,
        bookingCode: `HT-20261129-${codeSuffix}`,
        holdId: `hold-${Date.now()}`,
        tourSlug: tour.slug,
        tourTitle: tour.title,
        destinationName: `${tour.destination.name}, ${tour.destination.province}`,
        partnerName: tour.partner.companyName,
        partnerLicenseNo: tour.partner.travelLicenseNo,
        startDate: dep.startDate,
        endDate: dep.endDate,
        packageName: pkg.name,
        status: 'PENDING_PAYMENT',
        paymentStatus: 'INITIATED',
        refundStatus: 'NONE',
        holdStatus: 'ACTIVE',
        holdExpiresAt: expiresIso,
        seatCount: adultCount + childCount,
        currency: 'VND',
        subtotalAmountVnd,
        discountAmountVnd,
        totalAmountVnd,
        dueNowAmountVnd,
        paidAmountVnd: 0,
        refundedAmountVnd: 0,
        isDemoData: true,
        contact: payload.contact,
        priceSnapshot: {
          capturedAtUtc: nowIso,
          packageCode: pkg.code,
          adultUnitPriceVnd,
          childUnitPriceVnd,
          couponCode: discountAmountVnd > 0 ? 'HEALING200K' : undefined,
          discountAmountVnd,
        },
        policySnapshot: {
          capturedAtUtc: nowIso,
          minAge: tour.safetyRequirements.minAge,
          maxAge: tour.safetyRequirements.maxAge,
          fitnessLevel: tour.safetyRequirements.fitnessLevel,
          cancellationTiers: tour.cancellationTiers,
          weatherForceMajeureRefundPercent: 100,
        },
        statusHistory: [
          {
            status: 'PENDING_PAYMENT',
            timestampUtc: nowIso,
            note: 'Đã tạo lệnh giữ chỗ nguyên tử (TTL 15 phút) và lưu snapshot giá/chính sách.',
          },
        ],
      };

      setBookings((prev) => [newRecord, ...prev]);
      setActiveBookingId(newRecord.bookingId);
      showToast(
        `Đã giữ chỗ nguyên tử 15 phút cho mã đơn ${newRecord.bookingCode}. Vui lòng thanh toán để xác nhận.`,
        'success'
      );
      return newRecord;
    },
    [showToast]
  );

  const cancelCustomerBooking = useCallback(
    (bookingId: string, reason: string): BookingRecord | null => {
      let updatedRecord: BookingRecord | null = null;
      setBookings((prev) =>
        prev.map((bk) => {
          if (bk.bookingId !== bookingId) return bk;
          const quotedRefund = bk.paidAmountVnd > 0 ? Math.round(bk.paidAmountVnd * 1.0) : 0;
          updatedRecord = {
            ...bk,
            status: 'CANCELLED',
            holdStatus: 'RELEASED',
            refundStatus: bk.paidAmountVnd > 0 ? 'REQUESTED' : 'NONE',
            quotedRefundAmountVnd: quotedRefund,
            statusHistory: [
              ...bk.statusHistory,
              {
                status: 'CANCELLED',
                timestampUtc: new Date().toISOString(),
                note: `Khách yêu cầu hủy tour (${reason}). Tiền hoàn dự kiến theo snapshot: ${quotedRefund.toLocaleString('vi-VN')} ₫.`,
              },
            ],
          };
          return updatedRecord;
        })
      );
      if (updatedRecord) {
        showToast('Đã ghi nhận yêu cầu hủy đơn và tính tiền hoàn theo snapshot chính sách.', 'warning');
      }
      return updatedRecord;
    },
    [showToast]
  );

  const value = useMemo<AppContextValue>(
    () => ({
      user,
      switchRole,
      login,
      logout,
      updateProfile,
      favoriteSlugs,
      toggleFavorite,
      bookings,
      activeBookingId,
      createHoldBooking,
      cancelCustomerBooking,
      toasts,
      showToast,
      dismissToast,
    }),
    [
      user,
      switchRole,
      login,
      logout,
      updateProfile,
      favoriteSlugs,
      toggleFavorite,
      bookings,
      activeBookingId,
      createHoldBooking,
      cancelCustomerBooking,
      toasts,
      showToast,
      dismissToast,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
};

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error('useAppContext must be used within an AppProvider');
  }
  return ctx;
}
