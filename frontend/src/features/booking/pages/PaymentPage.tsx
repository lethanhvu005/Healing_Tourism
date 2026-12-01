import { useRef, useState } from "react";
import { Link, Navigate, useParams, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  fetchBooking,
  initiatePayment,
  simulateSandboxPaymentWebhook,
} from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { formatVnd } from "../../../utils/format";
import QueryState from "../../../components/ui/QueryState";
import { bookingStatusLabel } from "./BookingDetailPage";

export default function PaymentPage() {
  const { bookingId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const redirectStatus = searchParams.get("redirect_status");
  const qc = useQueryClient();
  const session = useAuthSession();
  const userId = session.data?.id || "";
  const [payDeposit, setPayDeposit] = useState(false);
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState("");
  const attempt = useRef<{ key: string; deposit: boolean } | null>(null);

  const bookingQuery = useQuery({
    queryKey: privateQueryKeys.booking(userId, bookingId),
    queryFn: ({ signal }) => fetchBooking(bookingId, signal),
    enabled: Boolean(userId && bookingId) && !session.isFetching,
    refetchInterval: 5000,
  });

  const invalidateBooking = async () => {
    await qc.invalidateQueries({ queryKey: privateQueryKeys.booking(userId, bookingId) });
    await qc.invalidateQueries({ queryKey: privateQueryKeys.myBookings(userId) });
  };

  const initMut = useMutation({
    mutationFn: () => {
      attempt.current ??= { key: crypto.randomUUID(), deposit: payDeposit };
      return initiatePayment(bookingId, attempt.current.deposit, attempt.current.key);
    },
    onSuccess: async (p) => {
      setErr("");
      setNotice(`Đã khởi tạo giao dịch ${p.paymentCode} (${formatVnd(p.amountDueVnd)}).`);
      await invalidateBooking();
      if (p.checkoutUrl?.startsWith('https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?')) window.location.assign(p.checkoutUrl);
    },
    onError: (e: Error) => setErr(e.message),
  });

  const simMut = useMutation({
    mutationFn: ({ paymentCode, outcome }: { paymentCode: string; outcome: "SUCCEEDED" | "FAILED" }) =>
      simulateSandboxPaymentWebhook(paymentCode, outcome),
    onSuccess: async (res) => {
      setErr("");
      setNotice(
        res.bookingStatus === "CONFIRMED"
          ? "Webhook máy chủ đã xác minh thanh toán thành công và chuyển giữ chỗ sang xác nhận."
          : `Kết quả xử lý webhook: ${res.outcome} (${res.bookingStatus}).`,
      );
      await invalidateBooking();
    },
    onError: (e: Error) => setErr(e.message),
  });

  if (session.isLoading) return <main className="content page">Đang xác minh phiên đăng nhập…</main>;
  if (!userId) return <Navigate to="/login" replace />;
  if (!bookingQuery.data) {
    return (
      <main className="content page">
        {bookingQuery.isLoading && <p>Đang tải thông tin thanh toán…</p>}
        <QueryState error={bookingQuery.error as Error} onRetry={() => void bookingQuery.refetch()} />
      </main>
    );
  }

  const booking = bookingQuery.data;
  const activePayment = booking.payments?.[0];

  return (
    <main className="content page">
      <Link to={`/my-bookings/${booking.id}`}>← Quay lại chi tiết đơn {booking.bookingCode}</Link>
      <h1>Thanh toán đơn {booking.bookingCode}</h1>
      <p>VNPay sandbox: chỉ dùng tài khoản/thẻ thử nghiệm, không thu tiền thật.</p>
      {booking.paymentSimulation && <p role="note">Chế độ mô phỏng nội bộ để kiểm thử, chưa phải giao dịch VNPay.</p>}
      {!booking.paymentAvailable && booking.status === 'PENDING_PAYMENT' && <p>Cổng thanh toán chưa được cấu hình.</p>}
      <p className="lead">{booking.priceSnapshot?.tourTitle}</p>

      {redirectStatus && booking.status !== "CONFIRMED" && (
        <div className="state" role="status">
          <strong>Đang chờ xác minh từ máy chủ</strong>
          <span>
            Tham số chuyển hướng trình duyệt (<code>redirect_status={redirectStatus}</code>) không tự động xác nhận đơn.
            Hệ thống chỉ xác nhận sau khi webhook HMAC từ cổng thanh toán được máy chủ kiểm chứng.
          </span>
        </div>
      )}

      {err && (
        <div className="state error-state" role="alert">
          {err}
        </div>
      )}
      {notice && (
        <div className="state" role="status">
          {notice}
        </div>
      )}

      <section className="detail-box">
        <h2>Trạng thái đơn từ máy chủ: {bookingStatusLabel(booking.status)}</h2>
        <p>Tổng thanh toán: <strong>{formatVnd(booking.finalAmountVnd)}</strong></p>
        {booking.priceSnapshot?.depositAmountVnd !== undefined && (
          <p>Số tiền đặt cọc theo chính sách: <strong>{formatVnd(booking.priceSnapshot.depositAmountVnd)}</strong></p>
        )}

        {booking.status === "PENDING_PAYMENT" && booking.paymentAvailable && (
          <div className="detail-actions">
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={payDeposit}
                disabled={Boolean(attempt.current)}
                onChange={(e) => setPayDeposit(e.target.checked)}
              />
              Thanh toán theo mức đặt cọc
            </label>
            <button
              type="button"
              className="primary-button"
              disabled={initMut.isPending}
              onClick={() => initMut.mutate()}
            >
              {initMut.isPending ? "Đang khởi tạo…" : "Tiếp tục thanh toán sandbox"}
            </button>
          </div>
        )}

        {activePayment && booking.paymentSimulation && booking.status === "PENDING_PAYMENT" && (
          <div className="detail-box">
            <h3>Cổng Sandbox: {activePayment.paymentCode} ({activePayment.status})</h3>
            <p>Số tiền cần thanh toán: {formatVnd(activePayment.amountDueVnd)}</p>
            <div className="detail-actions">
              <button
                type="button"
                className="primary-button"
                disabled={simMut.isPending}
                onClick={() => simMut.mutate({ paymentCode: activePayment.paymentCode, outcome: "SUCCEEDED" })}
              >
                Xác nhận thanh toán Sandbox (Webhook HMAC)
              </button>
              <button
                type="button"
                className="secondary-button"
                disabled={simMut.isPending}
                onClick={() => simMut.mutate({ paymentCode: activePayment.paymentCode, outcome: "FAILED" })}
              >
                Mô phỏng thanh toán thất bại (Thử lại an toàn)
              </button>
            </div>
          </div>
        )}

        {booking.status === "CONFIRMED" && (
          <div className="availability" role="status">
            <strong>Đơn đặt tour đã được xác nhận thành công!</strong>
            <p>Mã đơn: {booking.bookingCode} · Số khách: {booking.guestCount}</p>
            <Link to={`/my-bookings/${booking.id}`}>Xem phiếu xác nhận &amp; chi tiết đơn →</Link>
          </div>
        )}
      </section>
    </main>
  );
}
