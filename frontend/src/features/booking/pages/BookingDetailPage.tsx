import { ReviewForm } from '../../content/CustomerContent';
import { useEffect, useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiMutate, cancelBooking, fetchBooking, fetchBookingConfirmation } from '../../../services/api/authBookingApi';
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
  const qc = useQueryClient();
  const session = useAuthSession();
  const userId = session.data?.id || '';
  const [cancelMsg, setCancelMsg] = useState('');
  const [cancelErr, setCancelErr] = useState('');
  const query = useQuery({
    queryKey: privateQueryKeys.booking(userId, bookingId),
    queryFn: ({ signal }) => fetchBooking(bookingId, signal),
    enabled: Boolean(userId && bookingId) && !session.isFetching,
    refetchInterval: 10_000,
  });
  const confirmationQuery = useQuery({
    queryKey: [...privateQueryKeys.booking(userId, bookingId), 'confirmation'],
    queryFn: ({ signal }) => fetchBookingConfirmation(bookingId, signal),
    enabled: Boolean(userId && bookingId && query.data && ['CONFIRMED', 'IN_PROGRESS', 'COMPLETED'].includes(query.data.status)),
  });
  const cancelMut = useMutation({
    mutationFn: () => cancelBooking(bookingId, 'Khách hàng yêu cầu hủy từ trang chi tiết đơn.'),
    onSuccess: async (res) => {
      setCancelErr('');
      setCancelMsg(res.refundReviewRequired ? 'Đã hủy đơn. Chính sách hoàn tiền cần nhân viên xem xét.' : `Đã hủy đơn. Khoản hoàn dự kiến theo chính sách khi đặt: ${res.refundPercent}% (${formatVnd(res.expectedRefundVnd)}), chờ xử lý.`);
      await qc.invalidateQueries({ queryKey: privateQueryKeys.booking(userId, bookingId) });
      await qc.invalidateQueries({ queryKey: privateQueryKeys.myBookings(userId) });
    },
    onError: (e: Error) => setCancelErr(e.message),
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
          {booking.paymentAvailable && seconds > 0 && (
            <div className="detail-actions">
              <Link className="primary-button" to={`/payment/${booking.id}`}>Thanh toán Sandbox ngay</Link>
            </div>
          )}
        </>}
        {(booking.status === 'PENDING_PAYMENT' || booking.status === 'CONFIRMED') && (
          <div className="detail-actions">
            <button type="button" className="secondary-button" disabled={cancelMut.isPending} onClick={() => cancelMut.mutate()}>
              {cancelMut.isPending ? 'Đang xử lý hủy…' : 'Yêu cầu hủy đơn'}
            </button>
          </div>
        )}
        {cancelMsg && <p className="state" role="status">{cancelMsg}</p>}
        {cancelErr && <p className="state error-state" role="alert">{cancelErr}</p>}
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
    {booking.status === 'COMPLETED' && <ReviewForm bookingId={booking.id} />}
    <Link to="/support">Liên hệ hỗ trợ về đơn đặt tour</Link>
    <section className="detail-box"><h2>Lịch sử đơn</h2>
      <ol className="booking-history">{booking.history?.map((event, index) => <li key={index}>
        <strong>{bookingStatusLabel(event.status)}</strong> · {new Date(event.createdAt).toLocaleString('vi-VN')}<p>{event.reason}</p>
      </li>)}</ol>
    </section>
    {booking.status === 'CONFIRMED' && (
      <section className="detail-box">
        <h2>Đổi lịch khởi hành</h2>
        <p>Bạn có thể đổi sang lịch cùng giá còn chỗ. Với lịch có chênh lệch giá, vui lòng liên hệ hỗ trợ.</p>
        <form className="filter-panel" onSubmit={async (e) => {
          e.preventDefault();
          const fd = new FormData(e.currentTarget);
          const newDepartureId = String(fd.get('newDepartureId') || '').trim();
          if (!newDepartureId) return;
          setCancelErr('');
          setCancelMsg('');
          try {
            const res = await apiMutate<{ newStartDate: string; priceDeltaVnd: number }>(`/bookings/${booking.id}/reschedule/`, 'POST', { newDepartureId, reason: String(fd.get('reason') || '') });
            setCancelMsg(`Đã đổi sang lịch khởi hành ${res.newStartDate} (chênh lệch ${formatVnd(res.priceDeltaVnd)}).`);
            await query.refetch();
          } catch (err) {
            setCancelErr(err instanceof Error ? err.message : 'Không thể đổi lịch khởi hành.');
          }
        }}>
          <div className="filter-field"><label htmlFor="reschedule-dep">Mã lịch khởi hành mới</label><input id="reschedule-dep" name="newDepartureId" required placeholder="UUID lịch khởi hành cùng tour" /></div>
          <div className="filter-field"><label htmlFor="reschedule-reason">Lý do đổi lịch</label><input id="reschedule-reason" name="reason" maxLength={500} /></div>
          <button type="submit" className="secondary-button">Xác nhận đổi lịch</button>
        </form>
      </section>
    )}
    {['CONFIRMED', 'IN_PROGRESS', 'COMPLETED'].includes(booking.status) && confirmationQuery.data && (
      <section className="detail-box" aria-labelledby="booking-confirmation-title">
        <h2 id="booking-confirmation-title">Phiếu xác nhận &amp; mã QR</h2>
        <p>Mã đơn <strong>{confirmationQuery.data.bookingCode}</strong> đã được ký và xác minh từ máy chủ.</p>
        <a className="secondary-button" href={confirmationQuery.data.qrPayload} target="_blank" rel="noreferrer">
          Mở trang xác minh để quét mã
        </a>
        <p className="muted">Payload QR: <code>{confirmationQuery.data.qrPayload}</code></p>
      </section>
    )}
  </main>;
}
