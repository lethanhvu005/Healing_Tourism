import { useEffect, useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchBooking } from '../../../services/api/authBookingApi';
import { privateQueryKeys, useAuthSession } from '../../../services/api/queryKeys';
import { formatVnd } from '../../../utils/format';
import QueryState from '../../../components/ui/QueryState';
import '../styles/booking.css';

export const bookingStatusLabel = (status: string) => ({
  PENDING_PAYMENT: 'Chờ thanh toán', PENDING_CONFIRMATION: 'Chờ xác nhận', CONFIRMED: 'Đã xác nhận',
  IN_PROGRESS: 'Đang diễn ra', COMPLETED: 'Hoàn thành', CANCELLED: 'Đã hủy', EXPIRED: 'Đã hết hạn giữ chỗ',
  EXCEPTION_RECONCILE: 'Chờ đối soát',
}[status] || status);

export default function BookingDetailPage() {
  const { bookingId = '' } = useParams();
  const session = useAuthSession();
  const userId = session.data?.id || '';
  const query = useQuery({
    queryKey: privateQueryKeys.booking(userId, bookingId),
    queryFn: ({ signal }) => fetchBooking(bookingId, signal),
    enabled: Boolean(userId && bookingId) && !session.isFetching,
    refetchInterval: 10_000,
  });
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const timer = window.setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(timer); }, []);
  if (session.isLoading) return <main className="content page">Đang xác minh phiên đăng nhập…</main>;
  if (!userId) return <Navigate to="/login" replace />;
  if (!query.data) return <main className="content page">{query.isLoading && <p>Đang tải đơn đặt tour…</p>}<QueryState error={query.error as Error} onRetry={() => void query.refetch()} /></main>;
  const booking = query.data;
  const seconds = Math.max(0, Math.ceil(((booking.holdExpiresAt ? Date.parse(booking.holdExpiresAt) : now) - now) / 1000));
  return <main className="content page">
    <Link to="/my-bookings">← Đơn đặt tour của tôi</Link>
    <h1>Đơn {booking.bookingCode}</h1>
    <p className="lead">{booking.priceSnapshot?.tourTitle}</p>
    <p role="status">{bookingStatusLabel(booking.status)}</p>
    <div className="detail-meta-grid">
      <section className="detail-box"><h2>Chi tiết đặt chỗ</h2>
        <p>Khởi hành: {booking.priceSnapshot?.startDate} → {booking.priceSnapshot?.endDate}</p>
        <p>Gói: {booking.priceSnapshot?.packageName} · {booking.guestCount} khách</p>
        <strong>Tổng tiền đã ghi nhận: {formatVnd(booking.finalAmountVnd)}</strong>
        {booking.priceSnapshot?.voucher && <p>Ưu đãi {booking.priceSnapshot.voucher.code}: −{formatVnd(booking.priceSnapshot.discountAmountVnd || 0)}</p>}
        {booking.priceSnapshot?.depositAmountVnd !== undefined && <p>Đợt đầu theo chính sách: {formatVnd(booking.priceSnapshot.depositAmountVnd)}</p>}
        {booking.status === 'PENDING_PAYMENT' && <>
          <p>Giữ chỗ còn: {Math.floor(seconds / 60)} phút {seconds % 60} giây.</p>
          {!seconds && <p>Đã đến hạn giữ chỗ. Đang chờ máy chủ cập nhật trạng thái.</p>}
          {!booking.paymentAvailable && <p>Thanh toán trực tuyến chưa được mở. Đơn này chưa được thanh toán.</p>}
        </>}
      </section>
      <section className="detail-box"><h2>Liên hệ và người tham gia</h2>
        <p>{booking.contactName} · {booking.contactEmail} · {booking.contactPhone}</p>
        <ul>{booking.guests?.map((guest, index) => <li key={index}>{guest.fullName} · {guest.age} tuổi{guest.guardianName ? ` · Giám hộ: ${guest.guardianName}` : ''}</li>)}</ul>
      </section>
    </div>
    <section className="detail-box"><h2>Chính sách tại thời điểm đặt</h2>
      <p>{booking.policySnapshot?.cancellationPolicy}</p><p>{booking.policySnapshot?.weatherPolicy}</p>
      <p>{booking.policySnapshot?.childPolicy}</p>
    </section>
    <section className="detail-box"><h2>Lịch sử đơn</h2>
      <ol className="booking-history">{booking.history?.map((event, index) => <li key={index}>
        <strong>{bookingStatusLabel(event.status)}</strong> · {new Date(event.createdAt).toLocaleString('vi-VN')}<p>{event.reason}</p>
      </li>)}</ol>
    </section>
  </main>;
}
