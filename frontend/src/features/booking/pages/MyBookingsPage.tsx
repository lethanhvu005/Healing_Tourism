import { Link, Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchMyBookings } from "../../../services/api/authBookingApi";
import { privateQueryKeys, useAuthSession } from "../../../services/api/queryKeys";
import { formatVnd } from "../../../utils/format";
import QueryState from "../../../components/ui/QueryState";

export default function MyBookingsPage() {
  const meQuery = useAuthSession();
  const userId = meQuery.data?.id ?? "";
  const bookingsQuery = useQuery({
    queryKey: privateQueryKeys.myBookings(userId),
    queryFn: fetchMyBookings,
    enabled: Boolean(userId) && !meQuery.isFetching,
  });

  if (!meQuery.isLoading && !meQuery.data) return <Navigate to="/login" replace />;
  if (!userId) {
    return (
      <main className="content page">
        <div className="state">Đang xác minh phiên đăng nhập…</div>
      </main>
    );
  }

  return (
    <main className="content page">
      <h1>Đơn đặt tour của tôi</h1>
      {bookingsQuery.isLoading && <div className="state">Đang tải danh sách đơn…</div>}
      <QueryState
        error={bookingsQuery.error as Error | null}
        empty={!bookingsQuery.isLoading && !bookingsQuery.error && bookingsQuery.data?.length === 0}
        onRetry={() => void bookingsQuery.refetch()}
      />
      {bookingsQuery.data && bookingsQuery.data.length > 0 && (
        <div className="itinerary-list">
          {bookingsQuery.data.map((b) => (
            <article key={b.id} className="detail-box">
              <h2>
                Mã đơn: {b.bookingCode} · {b.status}
              </h2>
              <p>
                {b.priceSnapshot?.tourTitle} · Khởi hành: {b.priceSnapshot?.startDate} · {b.guestCount} khách
              </p>
              <strong>Tổng tiền đã ghi nhận: {formatVnd(b.finalAmountVnd)}</strong>
              <p><Link to={`/my-bookings/${b.id}`}>Xem chi tiết đơn</Link></p>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
